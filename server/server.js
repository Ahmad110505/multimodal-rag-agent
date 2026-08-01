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

app.use(cors());
app.use(express.json());
app.use(express.urlencoded({ extended: true }));

app.use(express.static(path.join(__dirname, 'public')));

app.get('/static/page_images/*', async (req, res) => {
  try {
    const imagePath = req.params[0];
    const targetUrl = `${PYTHON_BACKEND}/static/page_images/${imagePath}`;
    const response = await axios({
      method: 'get',
      url: targetUrl,
      responseType: 'stream',
    });
    res.setHeader('Content-Type', response.headers['content-type'] || 'image/png');
    response.data.pipe(res);
  } catch (error) {
    res.status(404).send('Rendered PDF Page Image Not Found');
  }
});

const upload = multer({ dest: path.join(__dirname, 'temp_uploads') });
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

// 2. Settings Management Proxy Endpoints
app.get('/api/settings', async (req, res) => {
  try {
    const pyRes = await axios.get(`${PYTHON_BACKEND}/api/settings`);
    res.json(pyRes.data);
  } catch (error) {
    res.status(500).json({ error: 'Failed to fetch settings', detail: error.message });
  }
});

app.post('/api/settings', async (req, res) => {
  try {
    const pyRes = await axios.post(`${PYTHON_BACKEND}/api/settings`, req.body);
    res.json(pyRes.data);
  } catch (error) {
    res.status(500).json({ error: 'Failed to update API key', detail: error.message });
  }
});

// 3. Case Management Proxy Endpoints
app.get('/api/cases', async (req, res) => {
  try {
    const pyRes = await axios.get(`${PYTHON_BACKEND}/api/cases`);
    res.json(pyRes.data);
  } catch (error) {
    res.status(500).json({ error: 'Failed to fetch cases', detail: error.message });
  }
});

app.post('/api/cases', async (req, res) => {
  try {
    const pyRes = await axios.post(`${PYTHON_BACKEND}/api/cases`, req.body);
    res.json(pyRes.data);
  } catch (error) {
    res.status(500).json({ error: 'Failed to create case', detail: error.message });
  }
});

app.get('/api/cases/:id', async (req, res) => {
  try {
    const pyRes = await axios.get(`${PYTHON_BACKEND}/api/cases/${req.params.id}`);
    res.json(pyRes.data);
  } catch (error) {
    res.status(500).json({ error: 'Failed to fetch case details', detail: error.message });
  }
});

app.post('/api/cases/:id/measurements', async (req, res) => {
  try {
    const pyRes = await axios.post(`${PYTHON_BACKEND}/api/cases/${req.params.id}/measurements`, req.body);
    res.json(pyRes.data);
  } catch (error) {
    res.status(500).json({ error: 'Failed to add measurement', detail: error.message });
  }
});

app.post('/api/cases/:id/notes', async (req, res) => {
  try {
    const pyRes = await axios.post(`${PYTHON_BACKEND}/api/cases/${req.params.id}/notes`, req.body);
    res.json(pyRes.data);
  } catch (error) {
    res.status(500).json({ error: 'Failed to add note', detail: error.message });
  }
});

// 4. Fetch Verified Models & Components
app.get('/api/models', async (req, res) => {
  try {
    const pyRes = await axios.get(`${PYTHON_BACKEND}/api/models`);
    res.json(pyRes.data);
  } catch (error) {
    res.status(500).json({ error: 'Failed to fetch models', detail: error.message });
  }
});

app.get('/api/components', async (req, res) => {
  try {
    const pyRes = await axios.get(`${PYTHON_BACKEND}/api/components`);
    res.json(pyRes.data);
  } catch (error) {
    res.status(500).json({ error: 'Failed to fetch components', detail: error.message });
  }
});

app.get('/api/documents', async (req, res) => {
  try {
    const pyDocs = await axios.get(`${PYTHON_BACKEND}/documents`);
    res.json(pyDocs.data);
  } catch (error) {
    res.status(500).json({ error: 'Failed to fetch document library', detail: error.message });
  }
});

// 5. Diagnostic Workstation Query
app.post('/api/query', upload.single('image'), async (req, res) => {
  const { user_query, case_id, selected_model, selected_manufacturer, selected_component } = req.body;
  const imageFile = req.file;

  if (!user_query && !imageFile) {
    return res.status(400).json({ error: 'user_query or image is required' });
  }

  try {
    const formData = new FormData();
    formData.append('user_query', user_query || 'Analyze laptop hardware component and identify fault.');
    if (case_id) formData.append('case_id', case_id);
    if (selected_model) formData.append('selected_model', selected_model);
    if (selected_manufacturer) formData.append('selected_manufacturer', selected_manufacturer);
    if (selected_component) formData.append('selected_component', selected_component);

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
    res.status(500).json({ error: 'Diagnostic execution failed', detail });
  } finally {
    if (imageFile && fs.existsSync(imageFile.path)) {
      fs.unlinkSync(imageFile.path);
    }
  }
});

app.get('*', (req, res) => {
  res.sendFile(path.join(__dirname, 'public', 'index.html'));
});

app.listen(PORT, () => {
  console.log(`====================================================`);
  console.log(`⚡ Express Diagnostic Web active on port ${PORT}`);
  console.log(`🌐 Web Interface: http://localhost:${PORT}`);
  console.log(`🔗 Connected Python Backend: ${PYTHON_BACKEND}`);
  console.log(`====================================================`);
});
