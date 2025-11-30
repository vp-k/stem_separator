const uploadArea = document.getElementById('upload-area');
const fileInput = document.getElementById('file-input');
const progressSection = document.getElementById('progress-section');
const resultsSection = document.getElementById('results-section');
const statusText = document.getElementById('status-text');
const stemsContainer = document.getElementById('stems-container');
const resetBtn = document.getElementById('reset-btn');

console.log("Script loaded");

// Drag & Drop handlers
// Drag & Drop handlers
uploadArea.addEventListener('click', (e) => {
    // Don't trigger upload if clicking the select box
    if (e.target.closest('#model-select')) {
        return;
    }
    console.log("Upload area clicked");
    fileInput.click();
});

uploadArea.addEventListener('dragover', (e) => {
    e.preventDefault();
    uploadArea.classList.add('dragover');
});

uploadArea.addEventListener('dragleave', () => {
    uploadArea.classList.remove('dragover');
});

uploadArea.addEventListener('drop', (e) => {
    e.preventDefault();
    uploadArea.classList.remove('dragover');
    if (e.dataTransfer.files.length) {
        handleUpload(e.dataTransfer.files[0]);
    }
});

fileInput.addEventListener('change', (e) => {
    if (e.target.files.length) {
        handleUpload(e.target.files[0]);
    }
});

resetBtn.addEventListener('click', () => {
    resultsSection.classList.add('hidden');
    uploadArea.classList.remove('hidden');
    fileInput.value = '';
    stemsContainer.innerHTML = '';
});

async function handleUpload(file) {
    // Show progress
    uploadArea.classList.add('hidden');
    progressSection.classList.remove('hidden');
    statusText.textContent = 'Uploading...';

    // Reset log container
    const logContainer = document.getElementById('log-container');
    if (logContainer) logContainer.textContent = '';

    const formData = new FormData();
    formData.append('file', file);

    const modelSelect = document.getElementById('model-select');
    if (modelSelect) {
        formData.append('model', modelSelect.value);
    }

    try {
        const response = await fetch('/upload', {
            method: 'POST',
            body: formData
        });

        if (!response.ok) throw new Error('Upload failed');

        const data = await response.json();
        pollStatus(data.task_id);

    } catch (error) {
        console.error(error);
        alert('Error uploading file');
        resetBtn.click();
    }
}

async function pollStatus(taskId) {
    statusText.textContent = 'Processing...';
    const logContainer = document.getElementById('log-container');

    const interval = setInterval(async () => {
        try {
            const response = await fetch(`/status/${taskId}`);
            const data = await response.json();

            if (data.log && logContainer) {
                logContainer.textContent = data.log;
                logContainer.scrollTop = logContainer.scrollHeight; // Auto-scroll
            }

            if (data.status === 'completed') {
                clearInterval(interval);
                showResults(data.stems);
            } else if (data.status === 'error') {
                clearInterval(interval);
                alert('Processing failed: ' + data.message);
                resetBtn.click();
            }
        } catch (error) {
            console.error(error);
        }
    }, 1000);
}

function showResults(stems) {
    progressSection.classList.add('hidden');
    resultsSection.classList.remove('hidden');
    stemsContainer.innerHTML = '';

    for (const [name, url] of Object.entries(stems)) {
        const card = document.createElement('div');
        card.className = 'stem-card';

        card.innerHTML = `
            <span class="stem-name">${name}</span>
            <audio controls src="${url}"></audio>
            <a href="${url}" download class="btn secondary" style="padding: 0.5rem; font-size: 0.8rem;">⬇</a>
        `;

        stemsContainer.appendChild(card);
    }
}
