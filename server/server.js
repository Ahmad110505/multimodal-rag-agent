const express = require('express');
const cors = require('cors');
const multer = require('multer');
const axios = require('axios');
const FormData = require('form-data');
const path = require('path');
const fs = require('fs');
require('dotenv').config({ path: path.join(__dirname, '../.env') });

const app = express();
const PORT = process.env.PORT || 3000;
const PYTHON_BACKEND = process.env.PYTHON_BACKEND_URL || 'http://localhost:8000';

// Enable CORS and JSON parsing
app.use(cors());
app.use(express.json());
app.use(express.urlencoded({ extended: true }));

// Serve static frontend files
app.use(express.static(path.join(__dirname, 'public')));

// Configure Multer for temp upload handling
const upload = multer({ dest: path.join(__dirname, 'temp_uploads') });

// Helper: Ensure temp upload dir exists
const tempUploadDir = path.join(__dirname, 'temp_uploads');
if (!fs.existsSync(tempUploadDir)) {
  fs.mkdirSync(tempUploadDir, { recursive: true });
}

// 1. Health Status Endpoint
app.get('/api/health', async (req, res) => {
  try {
    const pyHealth = await axios.get(`${PYTHON_BACKEND}/health`, { timeout: 3000 });
    res.json({
      status: 'online',
      node_server: 'healthy',
      python_backend: pyHealth.data
    });
  } catch (error) {
    res.status(503).json({
      status: 'degraded',
      node_server: 'healthy',
      python_backend: { status: 'offline', error: error.message }
    });
  }
});

// 2. Fetch Document Library Info
app.get('/api/documents', async (req, res) => {
  try {
    const pyDocs = await axios.get(`${PYTHON_BACKEND}/documents`);
    res.json(pyDocs.data);
  } catch (error) {
    res.status(500).json({ error: 'Failed to fetch document library', detail: error.message });
  }
});

// 3. Multimodal Diagnostic Query (Standard JSON Response)
app.post('/api/query', upload.single('image'), async (req, res) => {
  const { user_query } = req.body;
  const imageFile = req.file;

  if (!user_query) {
    return res.status(400).json({ error: 'user_query is required' });
  }

  try {
    const formData = new FormData();
    formData.append('user_query', user_query);

    if (imageFile) {
      formData.append('image', fs.createReadStream(imageFile.path), {
        filename: imageFile.originalname,
        contentType: imageFile.mimetype,
      });
    }

    const pyRes = await axios.post(`${PYTHON_BACKEND}/diagnose`, formData, {
      headers: formData.getHeaders(),
      timeout: 90000,
    });

    res.json(pyRes.data);
  } catch (error) {
    console.error('Error proxying to Python backend:', error.message);
    const detail = error.response ? error.response.data : error.message;
    res.status(500).json({ error: 'Multimodal RAG execution failed', detail });
  } finally {
    if (imageFile && fs.existsSync(imageFile.path)) {
      fs.unlinkSync(imageFile.path);
    }
  }
});

// 4. Server-Sent Events (SSE) Real-Time Response Streaming
app.post('/api/stream', upload.single('image'), async (req, res) => {
  const { user_query } = req.body;
  const imageFile = req.file;

  if (!user_query) {
    return res.status(400).json({ error: 'user_query is required' });
  }

  // Set SSE Headers
  res.setHeader('Content-Type', 'text/event-stream');
  res.setHeader('Cache-Control', 'no-cache');
  res.setHeader('Connection', 'keep-alive');

  const sendEvent = (event, data) => {
    res.write(`event: ${event}\ndata: ${JSON.stringify(data)}\n\n`);
  };

  try {
    sendEvent('status', { message: 'Initiating multimodal hardware diagnostic workflow...' });

    const formData = new FormData();
    formData.append('user_query', user_query);
    if (imageFile) {
      sendEvent('status', { message: 'Analyzing hardware photo with Gemini Vision...' });
      formData.append('image', fs.createReadStream(imageFile.path), {
        filename: imageFile.originalname,
        contentType: imageFile.mimetype,
      });
    }

    sendEvent('status', { message: 'Executing hybrid vector search (Dense + BM25 RRF)...' });

    const pyRes = await axios.post(`${PYTHON_BACKEND}/diagnose`, formData, {
      headers: formData.getHeaders(),
      timeout: 90000,
    });

    const result = pyRes.data;

    // Send retrieved context metadata first
    sendEvent('context', {
      visual_insights: result.visual_insights,
      sources: result.sources_retrieved || []
    });

    // Simulate real-time word-by-word streaming of final technician answer
    sendEvent('status', { message: 'Streaming diagnostic report...' });
    const fullText = result.answer || '';
    const chunks = fullText.split(' ');
    
    for (let i = 0; i < chunks.length; i++) {
      sendEvent('chunk', { text: (i === 0 ? '' : ' ') + chunks[i] });
      await new Promise((r) => setTimeout(r, 20));
    }

    sendEvent('done', { status: 'complete' });
  } catch (error) {
    console.error('SSE Proxy Error:', error.message);
    sendEvent('error', { message: error.message });
  } finally {
    if (imageFile && fs.existsSync(imageFile.path)) {
      fs.unlinkSync(imageFile.path);
    }
    res.end();
  }
});

// 5. Document Upload Endpoint
app.post('/api/upload', upload.single('file'), async (req, res) => {
  const uploadedFile = req.file;

  try {
    const formData = new FormData();
    if (uploadedFile) {
      formData.append('file', fs.createReadStream(uploadedFile.path), {
        filename: uploadedFile.originalname,
        contentType: uploadedFile.mimetype,
      });
    }

    const pyRes = await axios.post(`${PYTHON_BACKEND}/ingest`, formData, {
      headers: formData.getHeaders(),
      timeout: 120000,
    });

    res.json(pyRes.data);
  } catch (error) {
    res.status(500).json({ error: 'Manual upload & ingestion failed', detail: error.message });
  } finally {
    if (uploadedFile && fs.existsSync(uploadedFile.path)) {
      fs.unlinkSync(uploadedFile.path);
    }
  }
});

// Fallback to index.html for SPA behavior
app.get('*', (req, res) => {
  res.sendFile(path.join(__dirname, 'public', 'index.html'));
});

app.listen(PORT, () => {
  console.log(`====================================================`);
  console.log(`⚡ Express Multimodal Web Server active on port ${PORT}`);
  console.log(`🌐 Web App Interface: http://localhost:${PORT}`);
  console.log(`🔗 Connected Python Backend: ${PYTHON_BACKEND}`);
  console.log(`====================================================`);
});
