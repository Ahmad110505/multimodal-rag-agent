document.addEventListener('DOMContentLoaded', () => {
  // DOM Elements
  const messagesContainer = document.getElementById('messagesContainer');
  const queryForm = document.getElementById('queryForm');
  const userInput = document.getElementById('userInput');
  const sendBtn = document.getElementById('sendBtn');
  const attachBtn = document.getElementById('attachBtn');
  const fileInput = document.getElementById('fileInput');
  const dropZone = document.getElementById('dropZone');
  const attachmentStrip = document.getElementById('attachmentStrip');
  
  const visionInsightsPanel = document.getElementById('visionInsightsPanel');
  const sourcesPanel = document.getElementById('sourcesPanel');
  const statusDot = document.getElementById('statusDot');
  const statusText = document.getElementById('statusText');
  const docsCount = document.getElementById('docsCount');
  const uploadManualBtn = document.getElementById('uploadManualBtn');
  const manualFileInput = document.getElementById('manualFileInput');

  let selectedFile = null;

  // 1. Fetch Backend & Document Health
  async function checkHealth() {
    try {
      const res = await fetch('/api/health');
      const data = await res.json();
      if (data.status === 'online') {
        statusDot.style.backgroundColor = '#10b981';
        statusText.textContent = 'System Ready';
      } else {
        statusDot.style.backgroundColor = '#f59e0b';
        statusText.textContent = 'Backend Degraded';
      }
    } catch (e) {
      statusDot.style.backgroundColor = '#ef4444';
      statusText.textContent = 'Backend Offline';
    }
  }

  async function loadDocuments() {
    try {
      const res = await fetch('/api/documents');
      const data = await res.json();
      docsCount.textContent = `${data.total_documents || 0} Manuals (${data.total_chunks_indexed || 0} Chunks)`;
    } catch (e) {
      docsCount.textContent = 'Docs Library Active';
    }
  }

  checkHealth();
  loadDocuments();

  // 2. Drag & Drop File Handling
  ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
    dropZone.addEventListener(eventName, preventDefaults, false);
  });

  function preventDefaults(e) {
    e.preventDefault();
    e.stopPropagation();
  }

  ['dragenter', 'dragover'].forEach(eventName => {
    dropZone.addEventListener(eventName, () => dropZone.classList.add('dragover'), false);
  });

  ['dragleave', 'drop'].forEach(eventName => {
    dropZone.addEventListener(eventName, () => dropZone.classList.remove('dragover'), false);
  });

  dropZone.addEventListener('drop', (e) => {
    const files = e.dataTransfer.files;
    if (files.length > 0) {
      handleFileSelected(files[0]);
    }
  });

  attachBtn.addEventListener('click', () => fileInput.click());
  fileInput.addEventListener('change', (e) => {
    if (e.target.files.length > 0) {
      handleFileSelected(e.target.files[0]);
    }
  });

  function handleFileSelected(file) {
    selectedFile = file;
    attachmentStrip.innerHTML = '';

    if (file.type.startsWith('image/')) {
      const reader = new FileReader();
      reader.onload = (e) => {
        const thumb = document.createElement('div');
        thumb.className = 'thumb-card';
        thumb.innerHTML = `
          <img src="${e.target.result}" alt="Attachment">
          <button type="button" class="thumb-remove-btn" title="Remove image">&times;</button>
        `;
        thumb.querySelector('.thumb-remove-btn').addEventListener('click', clearFile);
        attachmentStrip.appendChild(thumb);
      };
      reader.readAsDataURL(file);
    } else {
      const thumb = document.createElement('div');
      thumb.className = 'thumb-card';
      thumb.style.display = 'flex';
      thumb.style.alignItems = 'center';
      thumb.style.justifyContent = 'center';
      thumb.style.fontSize = '0.75rem';
      thumb.style.padding = '4px';
      thumb.innerHTML = `
        📄 ${file.name.substring(0, 10)}...
        <button type="button" class="thumb-remove-btn">&times;</button>
      `;
      thumb.querySelector('.thumb-remove-btn').addEventListener('click', clearFile);
      attachmentStrip.appendChild(thumb);
    }
  }

  function clearFile() {
    selectedFile = null;
    fileInput.value = '';
    attachmentStrip.innerHTML = '';
  }

  // 3. Quick Chips Handler
  document.querySelectorAll('.chip[data-prompt]').forEach(chip => {
    chip.addEventListener('click', () => {
      userInput.value = chip.getAttribute('data-prompt');
      userInput.focus();
    });
  });

  // Auto-expand textarea
  userInput.addEventListener('input', () => {
    userInput.style.height = 'auto';
    userInput.style.height = (userInput.scrollHeight) + 'px';
  });

  // 4. Form Submit & Message Flow
  queryForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const query = userInput.value.trim();
    if (!query) return;

    // Append User Message to Canvas
    appendUserMessage(query, selectedFile);

    // Prepare FormData
    const formData = new FormData();
    formData.append('user_query', query);
    if (selectedFile) {
      formData.append('image', selectedFile);
    }

    // Reset Input Form
    userInput.value = '';
    userInput.style.height = 'auto';
    const currentFile = selectedFile;
    clearFile();

    // Append Bot Bubble with Typing Indicator
    const { botCard, bubble, statusSpan } = createBotMessageCard();

    let rawResponseText = '';

    // Trigger SSE Stream
    await streamDiagnosticQuery(
      formData,
      // onStatus
      (msg) => {
        statusSpan.textContent = msg;
      },
      // onContext
      (contextData) => {
        updateContextDrawer(contextData);
      },
      // onChunk
      (textChunk) => {
        statusSpan.style.display = 'none'; // hide loader status on first chunk
        rawResponseText += textChunk;
        bubble.innerHTML = renderMarkdown(rawResponseText);
        scrollToBottom();
      },
      // onError
      (errMsg) => {
        statusSpan.style.display = 'none';
        bubble.innerHTML = `<span style="color: #ef4444;">⚠️ Error: ${escapeHTML(errMsg)}</span>`;
      },
      // onComplete
      () => {
        scrollToBottom();
      }
    );
  });

  function appendUserMessage(text, file) {
    const card = document.createElement('div');
    card.className = 'message-card user';

    let imgHTML = '';
    if (file && file.type.startsWith('image/')) {
      const imgURL = URL.createObjectURL(file);
      imgHTML = `<div class="attached-image-preview"><img src="${imgURL}" alt="User upload"></div>`;
    }

    card.innerHTML = `
      <div class="avatar user">U</div>
      <div class="message-bubble">
        ${imgHTML}
        <p>${escapeHTML(text)}</p>
      </div>
    `;

    messagesContainer.appendChild(card);
    scrollToBottom();
  }

  function createBotMessageCard() {
    const card = document.createElement('div');
    card.className = 'message-card bot';

    const bubble = document.createElement('div');
    bubble.className = 'message-bubble';

    const statusSpan = document.createElement('div');
    statusSpan.className = 'typing-indicator';
    statusSpan.innerHTML = `
      <div class="dot"></div>
      <div class="dot"></div>
      <div class="dot"></div>
      <span style="margin-left: 8px; font-size: 0.8rem; color: #9ca3af;">Processing RAG agent pipeline...</span>
    `;

    bubble.appendChild(statusSpan);

    card.innerHTML = `<div class="avatar bot">⚡</div>`;
    card.appendChild(bubble);

    messagesContainer.appendChild(card);
    scrollToBottom();

    return { botCard: card, bubble, statusSpan };
  }

  function updateContextDrawer(data) {
    // 1. Update Gemini Vision Insights
    if (data.visual_insights) {
      visionInsightsPanel.innerHTML = renderMarkdown(data.visual_insights);
    } else {
      visionInsightsPanel.textContent = 'No image provided for visual inspection.';
    }

    // 2. Update Retrieved Sources
    sourcesPanel.innerHTML = '';
    const sources = data.sources || [];
    if (sources.length === 0) {
      sourcesPanel.innerHTML = '<p class="chunk-snippet">No specific manual passages retrieved.</p>';
      return;
    }

    sources.forEach(src => {
      const card = document.createElement('div');
      card.className = 'retrieved-chunk-card';

      const docName = src.product || src.document || 'Manual';
      const page = src.page_number ? `Page ${src.page_number}` : '';
      const score = src.score ? `Score: ${src.score}` : '';

      card.innerHTML = `
        <div class="chunk-meta">
          <span>📚 ${escapeHTML(docName)} (${page})</span>
          <span>${score}</span>
        </div>
        <div class="chunk-snippet">${escapeHTML(src.content || '')}</div>
      `;
      sourcesPanel.appendChild(card);
    });
  }

  function scrollToBottom() {
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
  }

  // 5. Upload New Manual Handler
  uploadManualBtn.addEventListener('click', () => manualFileInput.click());
  manualFileInput.addEventListener('change', async (e) => {
    if (e.target.files.length === 0) return;
    const file = e.target.files[0];

    const formData = new FormData();
    formData.append('file', file);

    uploadManualBtn.textContent = '⏳ Ingesting Manual into Qdrant...';

    try {
      const res = await fetch('/api/upload', {
        method: 'POST',
        body: formData
      });
      const data = await res.json();
      alert(`✅ Success: ${data.message || 'Manual ingested successfully!'}`);
      loadDocuments();
    } catch (err) {
      alert(`⚠️ Ingestion failed: ${err.message}`);
    } finally {
      uploadManualBtn.textContent = '+ Upload New Manual (PDF / MD)';
      manualFileInput.value = '';
    }
  });
});
