document.addEventListener('DOMContentLoaded', function() {
  const uploadArea = document.getElementById('uploadArea');
  const fileInput = document.getElementById('fileInput');
  const uploadPageBtn = document.getElementById('uploadPageBtn');
  const openAppBtn = document.getElementById('openAppBtn');
  const status = document.getElementById('status');

  // Get API URL from storage
  chrome.storage.local.get(['apiUrl', 'authToken'], function(result) {
    if (!result.apiUrl) {
      chrome.storage.local.set({ apiUrl: 'http://localhost:8000' });
    }
  });

  uploadArea.addEventListener('click', function() {
    fileInput.click();
  });

  fileInput.addEventListener('change', function(e) {
    const file = e.target.files[0];
    if (file) {
      uploadFile(file);
    }
  });

  uploadPageBtn.addEventListener('click', function() {
    chrome.tabs.query({ active: true, currentWindow: true }, function(tabs) {
      chrome.scripting.executeScript({
        target: { tabId: tabs[0].id },
        function: getPageContent
      }, function(results) {
        if (results && results[0]) {
          uploadPageContent(results[0].result);
        }
      });
    });
  });

  openAppBtn.addEventListener('click', function() {
    chrome.storage.local.get(['apiUrl'], function(result) {
      const apiUrl = result.apiUrl || 'http://localhost:8000';
      chrome.tabs.create({ url: apiUrl.replace('8000', '5173') });
    });
  });
});

function getPageContent() {
  return {
    title: document.title,
    url: window.location.href,
    content: document.body.innerText
  };
}

function showStatus(message, isError = false) {
  const status = document.getElementById('status');
  status.textContent = message;
  status.className = isError ? 'error' : 'success';
  status.style.display = 'block';
  setTimeout(() => {
    status.style.display = 'none';
  }, 3000);
}

async function uploadFile(file) {
  chrome.storage.local.get(['apiUrl', 'authToken'], async function(result) {
    const apiUrl = result.apiUrl || 'http://localhost:8000';
    const authToken = result.authToken;

    if (!authToken) {
      showStatus('Please login first', true);
      return;
    }

    const formData = new FormData();
    formData.append('file', file);

    try {
      const response = await fetch(`${apiUrl}/api/documents/upload`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${authToken}`
        },
        body: formData
      });

      if (response.ok) {
        showStatus('File uploaded successfully!');
      } else {
        showStatus('Upload failed', true);
      }
    } catch (error) {
      showStatus('Upload error: ' + error.message, true);
    }
  });
}

async function uploadPageContent(content) {
  chrome.storage.local.get(['apiUrl', 'authToken'], async function(result) {
    const apiUrl = result.apiUrl || 'http://localhost:8000';
    const authToken = result.authToken;

    if (!authToken) {
      showStatus('Please login first', true);
      return;
    }

    try {
      // Create a text file from page content
      const blob = new Blob([content.content], { type: 'text/plain' });
      const file = new File([blob], `${content.title}.txt`, { type: 'text/plain' });

      const formData = new FormData();
      formData.append('file', file);

      const response = await fetch(`${apiUrl}/api/documents/upload`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${authToken}`
        },
        body: formData
      });

      if (response.ok) {
        showStatus('Page content uploaded successfully!');
      } else {
        showStatus('Upload failed', true);
      }
    } catch (error) {
      showStatus('Upload error: ' + error.message, true);
    }
  });
}
