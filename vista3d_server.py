# vista3d_server.py
 
import os
import uuid
from flask import Flask, request, render_template_string, send_file, redirect, url_for, flash, after_this_request
import requests
 
UPLOAD_FOLDER = r"C:\Users\S241667\documents"  # Update this if your path changes
ALLOWED_EXTENSIONS = {'nii', 'nii.gz', 'nrrd'}
 
VISTA3D_API_URL = "http://localhost:8000/v1/vista3d/inference"
OUTPUT_FILE = "output.zip"
 
app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.secret_key = 'supersecretkey'  # Needed for flash messages
 
HTML_FORM = """
<!doctype html>
<title>Upload Medical Image for VISTA-3D Segmentation</title>
<h1>Upload NIfTI or NRRD File (.nii, .nii.gz, .nrrd)</h1>
{% with messages = get_flashed_messages() %}
  {% if messages %}
<ul>
    {% for message in messages %}
<li style="color:red;">{{ message }}</li>
    {% endfor %}
</ul>
  {% endif %}
{% endwith %}
<form method=post enctype=multipart/form-data>
<input type=file name=file>
<input type=submit value=Upload>
</form>
"""
 
def allowed_file(filename):
    filename = filename.lower()
    return (
        filename.endswith('.nii') or
        filename.endswith('.nii.gz') or
        filename.endswith('.nrrd')
    )
 
@app.route('/', methods=['GET', 'POST'])
def upload_file():
    if request.method == 'POST':
        if 'file' not in request.files:
            flash('No file part')
            return redirect(request.url)
        file = request.files['file']
        if file.filename == '':
            flash('No selected file')
            return redirect(request.url)
        if file and allowed_file(file.filename):
            ext = (
                '.nii.gz' if file.filename.lower().endswith('.nii.gz')
                else '.nii' if file.filename.lower().endswith('.nii')
                else '.nrrd'
            )
            unique_filename = f"{uuid.uuid4()}{ext}"
            file_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
            file.save(file_path)
 
            # Call VISTA-3D API
            try:
                payload = {"image": f"/data/{unique_filename}"}
                response = requests.post(
                    VISTA3D_API_URL,
                    json=payload,
                    stream=True
                )
                if response.status_code != 200:
                    flash(f"VISTA-3D API error: {response.text}")
                    os.remove(file_path)
                    return redirect(request.url)
 
                # Save output.zip
                output_path = os.path.join(app.config['UPLOAD_FOLDER'], OUTPUT_FILE)
                with open(output_path, "wb") as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        if chunk:
                            f.write(chunk)
 
                # Clean up uploaded file
                os.remove(file_path)
 
                @after_this_request
                def remove_file(response):
                    try:
                        os.remove(output_path)
                    except Exception:
                        pass
                    return response
 
                # Send output.zip to user
                return send_file(output_path, as_attachment=True)
 
            except Exception as e:
                flash(f"Error: {str(e)}")
                if os.path.exists(file_path):
                    os.remove(file_path)
                return redirect(request.url)
        else:
            flash('Invalid file type. Only .nii, .nii.gz, and .nrrd are allowed.')
            return redirect(request.url)
    return render_template_string(HTML_FORM)
 
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)