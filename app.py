import os
import re
from flask import Flask, render_template, request
from youtube_transcript_api import YouTubeTranscriptApi
from google import genai

app = Flask(__name__)

# Gemini API को सेटअप करना (यह Render की Settings से आपकी API Key लेगा)
client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))

def extract_video_id(url):
    # YouTube लिंक से वीडियो की ID निकालने का तरीका
    pattern = r'(?:v=|\/)([0-9A-Za-z_-]{11}).*'
    match = re.search(pattern, url)
    return match.group(1) if match else None

@app.route('/', methods=['GET', 'POST'])
def index():
    summary = ""
    error = ""
    if request.method == 'POST':
        youtube_url = request.form.get('youtube_url')
        video_id = extract_video_id(youtube_url)
        
        if not video_id:
            error = "कृपया एक सही YouTube लिंक डालें।"
        else:
            try:
                # वीडियो की ट्रांसक्रिप्ट (हिंदी या अंग्रेजी) निकालना
                transcript_list = YouTubeTranscriptApi.get_transcript(video_id, languages=['hi', 'en'])
                full_text = " ".join([item['text'] for item in transcript_list])
                
                # Gemini AI के लिए निर्देश (Prompt)
                prompt = f"""
                नीचे एक YouTube वीडियो की पूरी बातचीत (Transcript) दी गई है। 
                मेरी मांग यह है कि तुम इस पूरी बातचीत को ध्यान से पढ़ो और इसे बहुत ही साफ-सुथरे हिंदी भाषा में समराइज (Summarize) करो।
                
                नियम:
                1. सबसे पहले वीडियो का एक छोटा सा मुख्य निष्कर्ष (Overall Summary) लिखो।
                2. उसके बाद वीडियो में जिन-जिन मुख्य टॉपिक्स (Key Topics) पर बात की गई है, उन्हें अलग-अलग हेडिंग देकर बांटो।
                3. हर टॉपिक के अंदर बुलेट पॉइंट्स (Bullet Points) में डिटेल से बताओ कि उस टॉपिक में क्या खास बात कही गई थी, क्या अच्छा बताया गया था, या क्या मुख्य निष्कर्ष था।
                
                वीडियो की बातचीत:
                {full_text}
                """
                
                # Gemini 2.5 Flash मॉडल से जवाब जनरेट करना
                response = client.models.generate_content(
                    model='gemini-2.5-flash',
                    contents=prompt,
                )
                summary = response.text
                
            except Exception as e:
                error = f"माफ़ करें, इस वीडियो का डेटा नहीं निकाला जा सका। (कारण: वीडियो में सबटाइटल्स/CC बंद हो सकते हैं या कोई तकनीकी समस्या है। Details: {str(e)})"
                
    return render_template('index.html', summary=summary, error=error)

if __name__ == '__main__':
    app.run(debug=True)
