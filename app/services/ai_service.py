import os
import re
import time
import random
from groq import Groq

class AIService:
    def __init__(self):
        # 1. LOAD MULTI-KEYS
        env_key = os.getenv('GROQ_API_KEYS') or os.getenv('GROQ_API_KEY')
        self.api_keys = []
        if env_key:
            self.api_keys = [k.strip() for k in env_key.split(',') if k.strip()]
        
        # 2. MODEL: WAJIB 70B (Versi 3.3 paling stabil logikanya)
        self.MODEL_ID = "llama-3.3-70b-versatile"
        
        # 3. CHUNK BESAR
        # 45.000 Karakter agar konteks "Related Work" vs "Result" tidak terputus
        self.CHUNK_SIZE = 45000 
        self.OVERLAP = 1500

    def _get_random_key(self):
        if not self.api_keys: return None
        return random.choice(self.api_keys)

    def summarize(self, text, length, output_format):
        if not self.api_keys:
            return "Error: API Key tidak ditemukan."

        # Bersihkan noise
        clean_text = self._smart_clean(text)
        print(f"📊 Memproses Teks: {len(clean_text)} karakter.")

        # Proses
        return self._process_strict_queue(clean_text, length, output_format)

    def _smart_clean(self, text):
        """Membersihkan bagian yang sering bikin AI bingung (Daftar Pustaka)"""
        patterns = [r'\nDAFTAR PUSTAKA', r'\nREFERENCES', r'\nBIBLIOGRAPHY', r'\nLITERATUR CITED']
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match and match.start() > len(text) * 0.5: # Hanya jika di paruh akhir
                print("✂️ Memotong bagian Referensi/Daftar Pustaka.")
                text = text[:match.start()]
                break
        return " ".join(text.split())

    def _process_strict_queue(self, text, length, output_format):
        chunks = []
        start = 0
        while start < len(text):
            end = start + self.CHUNK_SIZE
            chunks.append(text[start:end])
            start = end - self.OVERLAP
        
        print(f"📦 Dokumen dibagi menjadi {len(chunks)} bagian analisis.")
        
        extracted_facts = []
        
        for i, chunk in enumerate(chunks):
            print(f"   👉 Ekstraksi Fakta Bagian {i+1}/{len(chunks)}...")
            
            # FASE 1: EKSTRAKSI DENGAN FILTER "RELATED WORK"
            facts = self._extract_facts_context_aware(chunk)
            if facts:
                extracted_facts.append(facts)
            
            if i < len(chunks) - 1:
                time.sleep(2)

        combined_facts = "\n\n".join(extracted_facts)
        
        # FASE 2: FINALISASI
        print("🏁 Menyusun Laporan Akhir...")
        return self._generate_final_report(combined_facts, length, output_format)

    def _extract_facts_context_aware(self, text):
        """
        PROMPT "SATPAM": Membedakan 'Current Study' vs 'Literature Review'.
        """
        sys_prompt = """
        PERAN: Analis Data Ilmiah Senior (Scientific Data Analyst).
        TUGAS: Ekstrak data dari potongan jurnal ini. Input bisa Bahasa Inggris/Indo, OUTPUT WAJIB INDONESIA.
        
        INSTRUKSI KHUSUS (ANTI-HALUSINASI):
        1. DETEKSI BAGIAN "RELATED WORK" / "LITERATURE REVIEW":
           - JANGAN mengambil data/angka dari bagian yang membahas penelitian orang lain (biasanya ada sitasi [1], [2], atau nama tahun (Smith, 2020)).
           - ABAIKAN semua klaim teknologi/metode yang bukan milik penulis paper ini.
           
        2. FOKUS PADA "PROPOSED METHOD" & "RESULTS":
           - HANYA ambil data yang merupakan kontribusi ASLI penulis.
           - Cari kata kunci: "We propose", "Our method", "In this paper", "Kami mengusulkan", "Hasil penelitian kami".
           
        3. AMBIL DATA VERBATIM (JANGAN MENGARANG):
           - Jika ada angka (Akurasi, TPS, P-Value, Dosis), salin PERSIS. 
           - Jika tidak ada angka, TULIS: "Tidak ada data kuantitatif spesifik."
           
        4. UNIVERSALITAS:
           - Teks bisa berupa IT, Kedokteran, Hukum, atau Ekonomi. 
           - Identifikasi ENTITAS UTAMA (Nama Obat, Nama Algoritma, Nama Pasal, Nama Teori) sesuai topik.

        OUTPUT (Format List):
        - [TOPIK UTAMA]: (Apa subjeknya?)
        - [METODE PENULIS]: (Apa yang mereka lakukan?)
        - [TEMUAN PENULIS]: (Data/Angka hasil eksperimen MEREKA SENDIRI)
        - [KESIMPULAN]: (Inti sari)
        """
        
        max_attempts = len(self.api_keys) * 2
        for attempt in range(max_attempts):
            key = self._get_random_key()
            client = Groq(api_key=key)
            try:
                completion = client.chat.completions.create(
                    messages=[
                        {"role": "system", "content": sys_prompt},
                        {"role": "user", "content": text}
                    ],
                    model=self.MODEL_ID,
                    temperature=0.0, # WAJIB 0.0 AGAR TIDAK KREATIF
                    stream=False,
                )
                return completion.choices[0].message.content
            except Exception as e:
                if "429" in str(e) or "413" in str(e):
                    time.sleep(1)
                    continue
                return ""
        return ""

    def _generate_final_report(self, text, length, output_format):
        key = self._get_random_key()
        client = Groq(api_key=key)
        
        # --- LOGIKA FORMATTING YANG DIPERBAIKI ---
        if output_format == 'terstruktur':
            structure = """
            [Format Markdown Terstruktur]
            ### 1. Abstrak Eksekutif (TL;DR)
            [Ringkasan 1 paragraf padat tentang kontribusi penulis]
            
            ### 2. Masalah & Latar Belakang
            [Jelaskan gap penelitian]
            
            ### 3. Metodologi (Proposed Method)
            [Jelaskan langkah/alat/bahan yang digunakan PENULIS]
            
            ### 4. Hasil & Temuan (Data Faktual)
            [Sebutkan angka/hasil konkret dari teks. JANGAN halusinasi angka.]
            
            ### 5. Kesimpulan
            """
            grammar_instr = "Gunakan poin-poin yang jelas dan terstruktur."
            
        elif output_format == 'formal':
            # --- FIX UNTUK FORMAT FORMAL (SATU PARAGRAF) ---
            structure = """
            [FORMAT NARASI TUNGGAL]
            Tuliskan ringkasan dalam BENTUK SATU PARAGRAF (Single Paragraph) yang panjang dan utuh.
            Gabungkan latar belakang, metode, hasil, dan kesimpulan menjadi satu cerita yang mengalir (koheren).
            JANGAN gunakan Bullet Points. JANGAN gunakan Heading. JANGAN ganti baris.
            """
            grammar_instr = "Gunakan bahasa Indonesia akademis baku. Mengalir seperti abstrak jurnal."
            
        else: # bullet
            structure = "Buat daftar Bullet Points yang detail."
            grammar_instr = "Gunakan simbol bullet (-)."

        sys_prompt = f"""
        PERAN: Editor Jurnal Ilmiah Profesional.
        TUGAS: Tulis ulang catatan data mentah ini menjadi ringkasan akhir.
        
        INPUT DATA MENTAH:
        {text[:2500]}...
        
        ATURAN PENULISAN:
        1. Bahasa: WAJIB BAHASA INDONESIA BAKU.
        2. Struktur: Ikuti instruksi ini -> {structure}
        3. Gaya Bahasa: {grammar_instr}
        4. Validitas: HANYA gunakan fakta yang ada di Input Data Mentah. Jangan tambah info dari luar.
        5. Panjang: {length}.
        """

        try:
            completion = client.chat.completions.create(
                messages=[
                    {"role": "system", "content": sys_prompt},
                    {"role": "user", "content": text}
                ],
                model=self.MODEL_ID,
                temperature=0.2, 
                stream=False,
            )
            return completion.choices[0].message.content
        except Exception as e:
            return f"Error Final: {str(e)}"