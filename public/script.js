// URL Backend Flask Anda
const API_URL = "http://localhost:5000/api/v1/summarize";

// DOM Elements
const dropZone = document.getElementById('dropZone');
const fileInput = document.getElementById('fileInput');
const btnBrowse = document.getElementById('btnBrowse');
const inputText = document.getElementById('inputText');
const btnSubmit = document.getElementById('btnSubmit');
const resultArea = document.getElementById('resultArea');
const outputText = document.getElementById('outputText');
const mainText = document.querySelector('.main-text');
const subText = document.querySelector('.sub-text');

// VARIABLE BARU: Untuk menyimpan teks PDF di memori sementara
let pdfExtractedText = ""; 

// --- 1. LOGIKA UPLOAD PDF (PDF.js) ---

btnBrowse.addEventListener('click', () => fileInput.click());

fileInput.addEventListener('change', (e) => {
    if (e.target.files.length) handleFile(e.target.files[0]);
});

dropZone.addEventListener('dragover', (e) => {
    e.preventDefault();
    dropZone.classList.add('dragover');
});

dropZone.addEventListener('dragleave', () => dropZone.classList.remove('dragover'));

dropZone.addEventListener('drop', (e) => {
    e.preventDefault();
    dropZone.classList.remove('dragover');
    if (e.dataTransfer.files.length) handleFile(e.dataTransfer.files[0]);
});

async function handleFile(file) {
    if (file.type !== 'application/pdf') {
        alert("Mohon upload file PDF!");
        return;
    }

    // UI Loading
    mainText.innerText = `📄 ${file.name}`;
    subText.innerText = "Sedang membaca file... (Teks disimpan di memori)";
    subText.style.color = "#ffbd2e"; 

    try {
        const text = await extractTextFromPDF(file);
        
        // Simpan ke variabel global, JANGAN masukkan ke inputText.value
        pdfExtractedText = text; 
        
        // Kosongkan manual input agar user paham sistem pakai PDF
        inputText.value = "";
        inputText.placeholder = "File PDF terdeteksi. Sistem akan memproses file tersebut. Ketik manual di sini jika ingin membatalkan penggunaan PDF.";
        inputText.disabled = true; // Lock sementara
        inputText.style.opacity = "0.5";

        subText.innerText = "✅ File siap! Klik tombol merah untuk meringkas.";
        subText.style.color = "#4caf50"; 
    } catch (err) {
        console.error(err);
        subText.innerText = "❌ Gagal membaca file.";
        subText.style.color = "#ff4b4b";
        pdfExtractedText = ""; // Reset jika gagal
    }
}

// Fungsi Helper PDF.js
async function extractTextFromPDF(file) {
    const arrayBuffer = await file.arrayBuffer();
    const pdf = await pdfjsLib.getDocument(arrayBuffer).promise;
    let fullText = "";

    for (let i = 1; i <= pdf.numPages; i++) {
        const page = await pdf.getPage(i);
        const textContent = await page.getTextContent();
        const pageText = textContent.items.map(item => item.str).join(' ');
        fullText += pageText + "\n";
    }
    return fullText;
}

// --- 2. LOGIKA API & FORMATTING ---

btnSubmit.addEventListener('click', async () => {
    // Ambil input manual user
    const manualText = inputText.value.trim();
    const length = document.getElementById('lengthOption').value;
    const format = document.getElementById('formatOption').value;

    let textToProcess = "";

    // LOGIKA PRIORITAS: Manual > PDF
    if (manualText.length > 0) {
        textToProcess = manualText;
        console.log("Mode: Teks Manual");
    } else if (pdfExtractedText.length > 0) {
        textToProcess = pdfExtractedText;
        console.log("Mode: Teks PDF");
    } else {
        alert("Mohon isi teks manual ATAU upload file PDF terlebih dahulu.");
        return;
    }

    // Set Loading State
    btnSubmit.disabled = true;
    btnSubmit.innerText = "Sedang Meringkas...";
    btnSubmit.style.opacity = "0.7";
    resultArea.classList.add('hidden');

    try {
        const response = await fetch(API_URL, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ 
                text: textToProcess, 
                length: length, 
                format: format 
            })
        });

        const data = await response.json();

        if (!response.ok) throw new Error(data.message || "Gagal menghubungi server");

        // --- BAGIAN FORMATTING OUTPUT (FIXED) ---
        resultArea.classList.remove('hidden');
        
        // 1. Ubah Markdown Bold (**) menjadi HTML <b>
        // 2. Ubah Newline (\n) menjadi <br>
        let formattedSummary = data.summary
            .replace(/\*\*(.*?)\*\*/g, '<b style="color: #fff; font-weight: 700;">$1</b>') 
            .replace(/\n/g, '<br>');

        // 3. Khusus format formal (paragraf), rapikan text-align
        if (format === 'formal') {
            formattedSummary = `<div style="text-align: justify; text-indent: 2em; line-height: 1.8;">${formattedSummary}</div>`;
        }

        // Tampilkan ke layar
        outputText.innerHTML = formattedSummary;
        
        // Scroll ke hasil
        resultArea.scrollIntoView({ behavior: 'smooth', block: 'start' });

    } catch (error) {
        alert("Error: " + error.message);
    } finally {
        btnSubmit.disabled = false;
        btnSubmit.innerText = "Ringkas Teks";
        btnSubmit.style.opacity = "1";
        
        // Unlock input text jika tadi pakai PDF
        if (pdfExtractedText) {
             inputText.disabled = false;
             inputText.style.opacity = "1";
             inputText.placeholder = "Paste artikel atau teks panjang Anda di sini...";
        }
    }
});

// Fitur Copy Button
document.getElementById('copyBtn').addEventListener('click', () => {
    navigator.clipboard.writeText(outputText.innerText);
    const originalText = document.getElementById('copyBtn').innerText;
    document.getElementById('copyBtn').innerText = "Disalin!";
    setTimeout(() => document.getElementById('copyBtn').innerText = originalText, 2000);
});