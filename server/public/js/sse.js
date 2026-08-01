/**
 * SSE Stream Processor & Markdown Renderer
 */

// Helper to escape HTML characters
function escapeHTML(str) {
  return str.replace(/[&<>'"]/g, 
    tag => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', "'": '&#39;', '"': '&quot;' }[tag] || tag)
  );
}

// Lightweight Markdown Renderer
function renderMarkdown(text) {
  if (!text) return '';

  let html = text;

  // Code blocks ```code```
  html = html.replace(/```([\s\S]*?)```/g, (match, code) => {
    return `<pre><code>${escapeHTML(code.trim())}</code></pre>`;
  });

  // Inline code `code`
  html = html.replace(/`([^`]+)`/g, (match, code) => {
    return `<code>${escapeHTML(code)}</code>`;
  });

  // Headers ###
  html = html.replace(/^### (.*$)/gim, '<h3>$1</h3>');
  html = html.replace(/^## (.*$)/gim, '<h2>$1</h2>');
  html = html.replace(/^# (.*$)/gim, '<h1>$1</h1>');

  // Bold **text**
  html = html.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');

  // Bullet points
  html = html.replace(/^\s*[-*]\s+(.*$)/gim, '<li>$1</li>');
  html = html.replace(/(<li>.*<\/li>)/g, '<ul>$1</ul>');

  // Paragraph breaks
  html = html.replace(/\n\n/g, '<br><br>');

  return html;
}

// SSE Query Stream Runner using Fetch Reader
async function streamDiagnosticQuery(formData, onStatus, onContext, onChunk, onError, onComplete) {
  try {
    const response = await fetch('/api/stream', {
      method: 'POST',
      body: formData
    });

    if (!response.ok) {
      throw new Error(`HTTP ${response.status}: ${response.statusText}`);
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder('utf-8');
    let buffer = '';

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split('\n\n');
      buffer = lines.pop() || '';

      for (const block of lines) {
        if (!block.trim()) continue;

        let eventType = 'message';
        let eventData = null;

        const blockLines = block.split('\n');
        for (const line of blockLines) {
          if (line.startsWith('event: ')) {
            eventType = line.replace('event: ', '').trim();
          } else if (line.startsWith('data: ')) {
            try {
              eventData = JSON.parse(line.replace('data: ', '').trim());
            } catch (e) {
              eventData = line.replace('data: ', '').trim();
            }
          }
        }

        if (eventType === 'status' && onStatus) {
          onStatus(eventData.message);
        } else if (eventType === 'context' && onContext) {
          onContext(eventData);
        } else if (eventType === 'chunk' && onChunk) {
          onChunk(eventData.text);
        } else if (eventType === 'error' && onError) {
          onError(eventData.message);
        } else if (eventType === 'done' && onComplete) {
          onComplete();
        }
      }
    }
  } catch (err) {
    if (onError) onError(err.message);
  }
}
