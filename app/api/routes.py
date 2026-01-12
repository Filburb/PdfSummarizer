from flask import Blueprint, request, jsonify
from app.services.ai_service import AIService

# Membuat Blueprint (Kelompok Rute)
api_bp = Blueprint('api', __name__)

@api_bp.route('/summarize', methods=['POST'])
def summarize_endpoint():
    try:
        # 1. Ambil data dari request user
        data = request.get_json()
        if not data:
            return jsonify({"error": "Data JSON tidak ditemukan"}), 400

        text = data.get('text', '')
        length = data.get('length', 'medium')
        output_format = data.get('format', 'paragraph')

        if not text:
            return jsonify({"error": "Teks tidak boleh kosong"}), 400

        # 2. Panggil Service AI
        ai = AIService()
        summary_result = ai.summarize(text, length, output_format)

        # 3. Kembalikan hasil
        return jsonify({
            "status": "success",
            "summary": summary_result
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500