<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Submit Assignment - Dyslexia Detection</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css">
    <style>
        body {
            background: #f8f9fa;
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
        }
        
        .navbar {
            background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }
        
        .form-container {
            max-width: 700px;
            margin: 40px auto;
            padding: 30px;
            background: white;
            border-radius: 15px;
            box-shadow: 0 5px 15px rgba(0,0,0,0.05);
        }
        
        .form-control {
            padding: 12px 15px;
            border-radius: 10px;
            border: 2px solid #e0e0e0;
        }
        
        .form-control:focus {
            border-color: #f093fb;
            box-shadow: 0 0 0 3px rgba(240, 147, 251, 0.1);
        }
        
        .btn-submit {
            background: linear-gradient(135deg, #f093fb, #f5576c);
            border: none;
            color: white;
            padding: 12px 30px;
            border-radius: 50px;
            font-weight: 600;
            width: 100%;
            transition: all 0.3s ease;
        }
        
        .btn-submit:hover {
            transform: translateY(-3px);
            box-shadow: 0 10px 20px rgba(240, 147, 251, 0.3);
        }
        
        .file-upload-area {
            border: 2px dashed #f093fb;
            border-radius: 10px;
            padding: 30px;
            text-align: center;
            margin: 20px 0;
            background: rgba(240, 147, 251, 0.05);
            cursor: pointer;
            transition: all 0.3s ease;
        }
        
        .file-upload-area:hover {
            background: rgba(240, 147, 251, 0.1);
        }
        
        .file-upload-area i {
            font-size: 3rem;
            color: #f093fb;
            margin-bottom: 15px;
        }
        
        .file-preview {
            margin-top: 10px;
            padding: 10px;
            background: #f8f9fa;
            border-radius: 5px;
            font-size: 0.9rem;
        }
        
        .type-selector {
            display: flex;
            gap: 10px;
            margin: 20px 0;
        }
        
        .type-option {
            flex: 1;
            text-align: center;
            padding: 15px;
            border: 2px solid #e0e0e0;
            border-radius: 10px;
            cursor: pointer;
            transition: all 0.3s ease;
        }
        
        .type-option.active {
            border-color: #f093fb;
            background: rgba(240, 147, 251, 0.1);
        }
        
        .type-icon {
            font-size: 1.5rem;
            margin-bottom: 10px;
        }
        
        .handwriting-icon {
            color: #667eea;
        }
        
        .speech-icon {
            color: #00b09b;
        }
    </style>
</head>
<body>
    <!-- Navigation -->
    <nav class="navbar navbar-expand-lg navbar-dark">
        <div class="container-fluid">
            <a class="navbar-brand" href="/parent-dashboard">
                <i class="fas fa-users me-2"></i>Parent Dashboard
            </a>
            <div class="navbar-nav ms-auto">
                <a class="nav-link" href="/parent-dashboard">
                    <i class="fas fa-home me-1"></i>Home
                </a>
                <a class="nav-link active" href="/parent/submit-assignment">
                    <i class="fas fa-upload me-1"></i>Submit Assignment
                </a>
                <a class="nav-link" href="/logout">
                    <i class="fas fa-sign-out-alt me-1"></i>Logout
                </a>
            </div>
        </div>
    </nav>

    <div class="form-container">
        <h2 class="mb-4"><i class="fas fa-upload me-2"></i>Submit Assignment</h2>
        
        {% if error %}
        <div class="alert alert-danger alert-dismissible fade show" role="alert">
            <i class="fas fa-exclamation-triangle me-2"></i>{{ error }}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        </div>
        {% endif %}
        
        {% if success %}
        <div class="alert alert-success alert-dismissible fade show" role="alert">
            <i class="fas fa-check-circle me-2"></i>{{ success }}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        </div>
        {% endif %}
        
        <form method="POST" enctype="multipart/form-data" id="assignmentForm">
            <div class="mb-4">
                <label class="form-label fw-bold">Select Child *</label>
                <select name="student_name" class="form-control" required>
                    <option value="">-- Select Child --</option>
                    {% for child in children %}
                    <option value="{{ child }}">{{ child }}</option>
                    {% endfor %}
                </select>
            </div>
            
            <div class="mb-4">
                <label class="form-label fw-bold">Assignment Type *</label>
                <div class="type-selector">
                    <div class="type-option handwriting-option active" onclick="selectType('handwriting')">
                        <div class="type-icon handwriting-icon">
                            <i class="fas fa-pen-fancy"></i>
                        </div>
                        <div>Handwriting</div>
                        <small class="text-muted">Upload image of writing</small>
                    </div>
                    <div class="type-option speech-option" onclick="selectType('speech')">
                        <div class="type-icon speech-icon">
                            <i class="fas fa-microphone-alt"></i>
                        </div>
                        <div>Speech</div>
                        <small class="text-muted">Upload audio recording</small>
                    </div>
                </div>
                <input type="hidden" name="type" id="selectedType" value="handwriting" required>
            </div>
            
            <!-- Handwriting Upload Area -->
            <div class="mb-4 handwriting-upload" id="handwritingUpload">
                <label class="form-label fw-bold">Handwriting Sample *</label>
                <div class="file-upload-area" onclick="document.getElementById('handwritingFile').click()">
                    <i class="fas fa-file-image"></i>
                    <h5>Upload Handwriting Image</h5>
                    <p class="text-muted">PNG, JPG, JPEG files (Max 16MB)</p>
                    <p class="small text-muted">Clear image of child's handwriting</p>
                </div>
                <input type="file" id="handwritingFile" name="file" 
                       class="file-input" accept=".png,.jpg,.jpeg" style="display: none;">
                <div id="handwritingPreview" class="file-preview"></div>
            </div>
            
            <!-- Speech Upload Area -->
            <div class="mb-4 speech-upload" id="speechUpload" style="display: none;">
                <label class="form-label fw-bold">Speech Sample *</label>
                <div class="file-upload-area" onclick="document.getElementById('speechFile').click()">
                    <i class="fas fa-file-audio"></i>
                    <h5>Upload Audio Recording</h5>
                    <p class="text-muted">WAV, MP3, M4A files (Max 16MB)</p>
                    <p class="small text-muted">Clear recording of child's speech</p>
                </div>
                <input type="file" id="speechFile" name="file" 
                       class="file-input" accept=".wav,.mp3,.m4a" style="display: none;">
                <div id="speechPreview" class="file-preview"></div>
            </div>
            
            <div class="alert alert-info">
                <i class="fas fa-info-circle me-2"></i>
                <strong>Note:</strong> Submitted assignments will be reviewed by the teacher. 
                You'll receive a notification when the teacher provides feedback.
            </div>
            
            <button type="submit" class="btn-submit" id="submitBtn">
                <i class="fas fa-paper-plane me-2"></i>Submit Assignment
            </button>
            
            <div class="text-center mt-3">
                <a href="/parent-dashboard" class="text-decoration-none">
                    <i class="fas fa-arrow-left me-1"></i>Back to Dashboard
                </a>
            </div>
        </form>
    </div>

    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/js/bootstrap.bundle.min.js"></script>
    <script>
        // File upload preview
        document.getElementById('handwritingFile').addEventListener('change', function(e) {
            const preview = document.getElementById('handwritingPreview');
            if (this.files.length > 0) {
                preview.innerHTML = `<i class="fas fa-check text-success me-2"></i>${this.files[0].name} (${formatBytes(this.files[0].size)})`;
            } else {
                preview.innerHTML = '';
            }
        });
        
        document.getElementById('speechFile').addEventListener('change', function(e) {
            const preview = document.getElementById('speechPreview');
            if (this.files.length > 0) {
                preview.innerHTML = `<i class="fas fa-check text-success me-2"></i>${this.files[0].name} (${formatBytes(this.files[0].size)})`;
            } else {
                preview.innerHTML = '';
            }
        });
        
        function selectType(type) {
            document.getElementById('selectedType').value = type;
            
            // Update UI
            document.querySelectorAll('.type-option').forEach(option => {
                option.classList.remove('active');
            });
            
            if (type === 'handwriting') {
                document.querySelector('.handwriting-option').classList.add('active');
                document.getElementById('handwritingUpload').style.display = 'block';
                document.getElementById('speechUpload').style.display = 'none';
                document.getElementById('handwritingFile').required = true;
                document.getElementById('speechFile').required = false;
            } else {
                document.querySelector('.speech-option').classList.add('active');
                document.getElementById('handwritingUpload').style.display = 'none';
                document.getElementById('speechUpload').style.display = 'block';
                document.getElementById('handwritingFile').required = false;
                document.getElementById('speechFile').required = true;
            }
        }
        
        function formatBytes(bytes, decimals = 2) {
            if (bytes === 0) return '0 Bytes';
            const k = 1024;
            const dm = decimals < 0 ? 0 : decimals;
            const sizes = ['Bytes', 'KB', 'MB', 'GB'];
            const i = Math.floor(Math.log(bytes) / Math.log(k));
            return parseFloat((bytes / Math.pow(k, i)).toFixed(dm)) + ' ' + sizes[i];
        }
        
        // Form validation
        document.getElementById('assignmentForm').addEventListener('submit', function(e) {
            const selectedType = document.getElementById('selectedType').value;
            const studentName = document.querySelector('[name="student_name"]').value;
            
            if (!studentName) {
                alert('Please select a child');
                e.preventDefault();
                return;
            }
            
            if (selectedType === 'handwriting') {
                const handwritingFile = document.getElementById('handwritingFile').files[0];
                if (!handwritingFile) {
                    alert('Please upload a handwriting file');
                    e.preventDefault();
                    return;
                }
            } else {
                const speechFile = document.getElementById('speechFile').files[0];
                if (!speechFile) {
                    alert('Please upload a speech file');
                    e.preventDefault();
                    return;
                }
            }
        });
    </script>
</body>
</html>
</html>