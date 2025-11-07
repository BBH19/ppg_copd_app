const form = document.getElementById('uploadForm');
const resultBox = document.getElementById('result');
const fileInput = document.getElementById('ppgFile');
const fileName = document.getElementById('fileName');

// ---------------------------
// 🧠 File selection handling
// ---------------------------
fileInput.addEventListener('change', () => {
  if (fileInput.files.length) {
    fileName.textContent = `📂 ${fileInput.files[0].name}`;
    resultBox.innerHTML = ''; // clear previous result
  } else {
    fileName.textContent = 'No file selected';
  }
});

// ---------------------------
// ⚙️ Form submission
// ---------------------------
form.addEventListener('submit', async (e) => {
  e.preventDefault();

  // check if a file is selected
  if (!fileInput.files.length) {
    resultBox.innerHTML = '⚠️ Please select a file before analysis.';
    return;
  }

  const file = fileInput.files[0];
  const allowedExtensions = ['.mat', '.csv', '.txt', '.npz'];
  const fileExt = file.name.slice(file.name.lastIndexOf('.')).toLowerCase();

  // check file format
  if (!allowedExtensions.includes(fileExt)) {
    resultBox.innerHTML = `
      ❌ Unsupported file format: <b>${fileExt}</b><br>
      Accepted formats: ${allowedExtensions.join(', ')}
    `;
    return;
  }

  // prepare upload
  const formData = new FormData();
  formData.append('ppg_file', file);
  resultBox.innerHTML = '⏳ Analyzing the signal, please wait...';

  try {
    const response = await fetch('/predict', {
      method: 'POST',
      body: formData
    });

    const data = await response.json();

    // handle backend error
    if (data.error) {
      resultBox.innerHTML = `
        ⚠️ <b>Error detected:</b><br>
        <code>${data.error}</code>
      `;
      resultBox.style.color = '#000000ff';
      return;
    }

    // ✅ Display result
    const emoji = data.prediction.includes('No COPD') ? '✅' : '⚠️';
    resultBox.style.color = data.prediction.includes('No COPD') ? '#15803d' : '#01659eff';
    resultBox.innerHTML = `
      ${emoji} <strong>${data.prediction}</strong><br>
      📊 Average probability: <b>${data.probability}</b><br>
    `;

  } catch (err) {
    console.error('Fetch error:', err);
    resultBox.innerHTML = '❌ Server error. Please try again later.';
    resultBox.style.color = '#b91c1c';
  }
});
