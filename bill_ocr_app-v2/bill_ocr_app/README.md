# Bill OCR & NER Extractor (Flask + LM Studio LFM + SQLite)

## Setup & Run

1. **Start LM Studio Local Server:**
   - Load a Vision-capable **LFM** model in LM Studio.
   - Open the **Local Server** tab (`<->`) and start the server on `http://localhost:1234`.

2. **Install Python Dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the Flask App:**
   ```bash
   python app.py
   ```

4. Open `http://127.0.0.1:5000` in your browser.
