// -----------------------------
// Analyze Sample Button
// -----------------------------
analyzeSampleBtn.addEventListener('click', () => {
    const sampleType = document.getElementById('sampleType').value;
    const childName = document.getElementById('childName').value;
    const childAge = document.getElementById('childAge').value;
    const childGrade = document.getElementById('childGrade').value;

    if (!uploadedFile) {
        alert("Please upload a file first");
        return;
    }

    const formData = new FormData();
    formData.append('childName', childName);
    formData.append('childAge', childAge);
    formData.append('childGrade', childGrade);

    // Handle multimodal
    if (sampleType === 'handwriting') {
        formData.append('handwriting', uploadedFile);
        fetch('/api/analyze/handwriting', {
            method: 'POST',
            body: formData
        })
        .then(res => res.json())
        .then(data => showResults(data, sampleType))
        .catch(err => console.error(err));

    } else if (sampleType === 'speech') {
        formData.append('speech', uploadedFile);
        fetch('/api/analyze/speech', {
            method: 'POST',
            body: formData
        })
        .then(res => res.json())
        .then(data => showResults(data, sampleType))
        .catch(err => console.error(err));

    } else if (sampleType === 'multimodal') {
        if (!handwritingFileInput.files[0] || !speechFileInput.files[0]) {
            alert("Please upload both handwriting and speech files for multimodal analysis.");
            return;
        }
        formData.append('handwriting', handwritingFileInput.files[0]);
        formData.append('speech', speechFileInput.files[0]);

        fetch('/api/analyze/multimodal', {
            method: 'POST',
            body: formData
        })
        .then(res => res.json())
        .then(data => showResults(data, sampleType))
        .catch(err => console.error(err));
    }
});

// -----------------------------
// Function to Show Results
// -----------------------------
function showResults(data, sampleType) {
    // Display risk level or prediction
    let riskLevelText = '';
    if (sampleType === 'handwriting') {
        riskLevelText = data.risk_level ? data.risk_level : 'Moderate';
    } else if (sampleType === 'speech') {
        riskLevelText = data.risk_level ? data.risk_level : 'Moderate';
    } else if (sampleType === 'multimodal') {
        riskLevelText = data.final_prediction ? data.final_prediction : 'Moderate';
    }

    document.getElementById('riskLevel').textContent = riskLevelText;

    // Update which analysis section to show
    if (sampleType === 'handwriting') {
        document.getElementById('handwritingResults').style.display = 'block';
        document.getElementById('speechResults').style.display = 'none';
    } else if (sampleType === 'speech') {
        document.getElementById('handwritingResults').style.display = 'none';
        document.getElementById('speechResults').style.display = 'block';
    } else {
        document.getElementById('handwritingResults').style.display = 'block';
        document.getElementById('speechResults').style.display = 'block';
    }

    showSection(resultsSection);
    updateStepIndicator(step4);
}

// -----------------------------
// Update SampleType select to handle multimodal
// -----------------------------
sampleTypeSelect.addEventListener('change', () => {
    const sampleType = sampleTypeSelect.value;
    if (sampleType === 'handwriting') {
        handwritingUploadArea.style.display = 'block';
        speechUploadArea.style.display = 'none';
        analyzeSampleBtn.disabled = !handwritingFileInput.files[0];
    } else if (sampleType === 'speech') {
        handwritingUploadArea.style.display = 'none';
        speechUploadArea.style.display = 'block';
        analyzeSampleBtn.disabled = !speechFileInput.files[0];
    } else if (sampleType === 'multimodal') {
        handwritingUploadArea.style.display = 'block';
        speechUploadArea.style.display = 'block';
        analyzeSampleBtn.disabled = !(handwritingFileInput.files[0] && speechFileInput.files[0]);
    } else {
        handwritingUploadArea.style.display = 'none';
        speechUploadArea.style.display = 'none';
        analyzeSampleBtn.disabled = true;
    }
});

// Enable Analyze button if files are uploaded
handwritingFileInput.addEventListener('change', () => {
    uploadedFile = handwritingFileInput.files[0];
    analyzeSampleBtn.disabled = false;
});
speechFileInput.addEventListener('change', () => {
    uploadedFile = speechFileInput.files[0];
    analyzeSampleBtn.disabled = false;
});
