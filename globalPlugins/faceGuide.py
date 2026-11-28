import os
import sys
import threading
import time
import datetime

import addonHandler
import globalPluginHandler
import ui
import tones
import speech
import json
import webbrowser
import globalVars
import gui

addonHandler.initTranslation()

# FaceGuide Modern - accessible spoken corrections and movement beeps.
LIB = os.path.join(os.path.dirname(__file__), "lib")
BASE = os.path.dirname(os.path.dirname(__file__))

if LIB not in sys.path:
    sys.path.insert(0, LIB)

if hasattr(os, "add_dll_directory"):
    for dll_dir in (
        os.path.join(LIB, "opencv_python.libs"),
        os.path.join(LIB, "numpy.libs"),
    ):
        if os.path.isdir(dll_dir):
            try:
                os.add_dll_directory(dll_dir)
            except OSError:
                pass

import cv2


class GlobalPlugin(globalPluginHandler.GlobalPlugin):
    scriptCategory = "FaceGuide Modern"

    SETTINGS_FILE = "faceGuideModern-settings.json"
    DEFAULT_SETTINGS = {
        "language": "en",
        "direction": "normal",
        "verbosity": "normal",
        "feedback": "voice_beeps",
        "sensitivity": "medium",
        "repeat_seconds": 10,
        "mirror": True,
        "selfie_folder": "",
        "selfie_prefix": "FaceGuide_Selfie",
    }
    LANGUAGES = [
        ("en", "English"), ("hi", "हिन्दी (Hindi)"), ("kn", "ಕನ್ನಡ (Kannada)"),
        ("ml", "മലയാളം (Malayalam)"), ("ta", "தமிழ் (Tamil)"),
        ("te", "తెలుగు (Telugu)"), ("mr", "मराठी (Marathi)"),
        ("fr", "Français"), ("ru", "Русский"),
    ]
    # Core guidance phrases are translated locally; unknown technical text falls
    # back to English so that no announcement becomes empty or misleading.
    TRANSLATIONS = {
        "hi": {
            "FaceGuide Modern started.": "FaceGuide Modern शुरू हो गया है।",
            "FaceGuide Modern stopped.": "FaceGuide Modern बंद हो गया है।",
            "Camera ready. Looking for your face.": "कैमरा तैयार है। आपका चेहरा खोजा जा रहा है।",
            "Camera could not be opened.": "कैमरा नहीं खुल सका।",
            "No face detected. Face the camera and improve the light in front of you.": "चेहरा नहीं मिला। कैमरे की ओर देखें और सामने रोशनी बढ़ाएँ।",
            "Face position is good. Keep your head still.": "चेहरे की स्थिति सही है। सिर स्थिर रखें।",
            "Your face is left of the target area. Move your head about 2 centimeters to your RIGHT.": "आपका चेहरा लक्ष्य क्षेत्र से बाईं ओर है। सिर लगभग 2 सेंटीमीटर दाईं ओर ले जाएँ।",
            "Your face is right of the target area. Move your head about 2 centimeters to your LEFT.": "आपका चेहरा लक्ष्य क्षेत्र से दाईं ओर है। सिर लगभग 2 सेंटीमीटर बाईं ओर ले जाएँ।",
            "Your face is too high. Lower your head about 2 centimeters.": "चेहरा बहुत ऊपर है। सिर लगभग 2 सेंटीमीटर नीचे करें।",
            "Your face is too low. Raise your head about 2 centimeters.": "चेहरा बहुत नीचे है। सिर लगभग 2 सेंटीमीटर ऊपर करें।",
            "Lighting is too low on your face. Add light in front of you.": "चेहरे पर रोशनी कम है। सामने रोशनी बढ़ाएँ।",
            "Lighting is good.": "रोशनी अच्छी है।",
        },
        "kn": {
            "FaceGuide Modern started.": "FaceGuide Modern ಪ್ರಾರಂಭವಾಗಿದೆ.",
            "FaceGuide Modern stopped.": "FaceGuide Modern ನಿಲ್ಲಿಸಲಾಗಿದೆ.",
            "Camera ready. Looking for your face.": "ಕ್ಯಾಮೆರಾ ಸಿದ್ಧವಾಗಿದೆ. ನಿಮ್ಮ ಮುಖವನ್ನು ಹುಡುಕಲಾಗುತ್ತಿದೆ.",
            "Camera could not be opened.": "ಕ್ಯಾಮೆರಾವನ್ನು ತೆರೆಯಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ.",
            "No face detected. Face the camera and improve the light in front of you.": "ಮುಖ ಪತ್ತೆಯಾಗಿಲ್ಲ. ಕ್ಯಾಮೆರಾವನ್ನು ಎದುರಿಸಿ ಮತ್ತು ಮುಂದೆ ಬೆಳಕನ್ನು ಹೆಚ್ಚಿಸಿ.",
            "Face position is good. Keep your head still.": "ಮುಖದ ಸ್ಥಾನ ಸರಿಯಾಗಿದೆ. ತಲೆಯನ್ನು ಸ್ಥಿರವಾಗಿಡಿ.",
            "Your face is left of the target area. Move your head about 2 centimeters to your RIGHT.": "ನಿಮ್ಮ ಮುಖ ಗುರಿ ಪ್ರದೇಶದ ಎಡಭಾಗದಲ್ಲಿದೆ. ತಲೆಯನ್ನು ಸುಮಾರು 2 ಸೆಂಟಿಮೀಟರ್ ಬಲಕ್ಕೆ ಸರಿಸಿ.",
            "Your face is right of the target area. Move your head about 2 centimeters to your LEFT.": "ನಿಮ್ಮ ಮುಖ ಗುರಿ ಪ್ರದೇಶದ ಬಲಭಾಗದಲ್ಲಿದೆ. ತಲೆಯನ್ನು ಸುಮಾರು 2 ಸೆಂಟಿಮೀಟರ್ ಎಡಕ್ಕೆ ಸರಿಸಿ.",
            "Your face is too high. Lower your head about 2 centimeters.": "ನಿಮ್ಮ ಮುಖ ತುಂಬಾ ಮೇಲಿದ್ದರೆ ತಲೆಯನ್ನು ಸುಮಾರು 2 ಸೆಂಟಿಮೀಟರ್ ಕೆಳಕ್ಕೆ ಇಳಿಸಿ.",
            "Your face is too low. Raise your head about 2 centimeters.": "ನಿಮ್ಮ ಮುಖ ತುಂಬಾ ಕೆಳಗಿದ್ದರೆ ತಲೆಯನ್ನು ಸುಮಾರು 2 ಸೆಂಟಿಮೀಟರ್ ಮೇಲಕ್ಕೆತ್ತಿ.",
            "Lighting is too low on your face. Add light in front of you.": "ಮುಖದ ಮೇಲೆ ಬೆಳಕು ಕಡಿಮೆಯಿದೆ. ನಿಮ್ಮ ಮುಂದೆ ಬೆಳಕನ್ನು ಹೆಚ್ಚಿಸಿ.",
            "Lighting is good.": "ಬೆಳಕು ಚೆನ್ನಾಗಿದೆ.",
        },
        "ta": {
            "FaceGuide Modern started.": "FaceGuide Modern தொடங்கப்பட்டது.",
            "FaceGuide Modern stopped.": "FaceGuide Modern நிறுத்தப்பட்டது.",
            "Camera ready. Looking for your face.": "கேமரா தயார். உங்கள் முகம் தேடப்படுகிறது.",
            "Camera could not be opened.": "கேமராவைத் திறக்க முடியவில்லை.",
            "No face detected. Face the camera and improve the light in front of you.": "முகம் கண்டறியப்படவில்லை. கேமராவை நோக்கி அமர்ந்து முன்புற ஒளியை அதிகரிக்கவும்.",
            "Face position is good. Keep your head still.": "முகத்தின் நிலை சரியாக உள்ளது. தலையை அசைக்காமல் வைக்கவும்.",
            "Your face is left of the target area. Move your head about 2 centimeters to your RIGHT.": "உங்கள் முகம் இலக்கு பகுதியின் இடப்புறம் உள்ளது. தலையை சுமார் 2 சென்டிமீட்டர் வலப்புறம் நகர்த்தவும்.",
            "Your face is right of the target area. Move your head about 2 centimeters to your LEFT.": "உங்கள் முகம் இலக்கு பகுதியின் வலப்புறம் உள்ளது. தலையை சுமார் 2 சென்டிமீட்டர் இடப்புறம் நகர்த்தவும்.",
            "Your face is too high. Lower your head about 2 centimeters.": "உங்கள் முகம் மிகவும் உயரமாக உள்ளது. தலையை சுமார் 2 சென்டிமீட்டர் கீழே இறக்கவும்.",
            "Your face is too low. Raise your head about 2 centimeters.": "உங்கள் முகம் மிகவும் தாழ்வாக உள்ளது. தலையை சுமார் 2 சென்டிமீட்டர் மேலே உயர்த்தவும்.",
            "Lighting is too low on your face. Add light in front of you.": "உங்கள் முகத்தில் ஒளி குறைவாக உள்ளது. முன்புறத்தில் ஒளியை அதிகரிக்கவும்.",
            "Lighting is good.": "ஒளி நன்றாக உள்ளது.",
        },
        "te": {
            "FaceGuide Modern started.": "FaceGuide Modern ప్రారంభమైంది.",
            "FaceGuide Modern stopped.": "FaceGuide Modern ఆపబడింది.",
            "Camera ready. Looking for your face.": "కెమెరా సిద్ధంగా ఉంది. మీ ముఖం కోసం వెతుకుతోంది.",
            "Camera could not be opened.": "కెమెరాను తెరవలేకపోయాము.",
            "No face detected. Face the camera and improve the light in front of you.": "ముఖం గుర్తించబడలేదు. కెమెరా వైపు చూడండి, ముందు వెలుతురును పెంచండి.",
            "Face position is good. Keep your head still.": "ముఖం సరైన స్థానంలో ఉంది. తలను కదపకుండా ఉంచండి.",
            "Your face is left of the target area. Move your head about 2 centimeters to your RIGHT.": "మీ ముఖం లక్ష్య ప్రాంతానికి ఎడమవైపు ఉంది. తలను సుమారు 2 సెంటీమీటర్లు కుడివైపుకు జరపండి.",
            "Your face is right of the target area. Move your head about 2 centimeters to your LEFT.": "మీ ముఖం లక్ష్య ప్రాంతానికి కుడివైపు ఉంది. తలను సుమారు 2 సెంటీమీటర్లు ఎడమవైపుకు జరపండి.",
            "Your face is too high. Lower your head about 2 centimeters.": "మీ ముఖం చాలా పైకి ఉంది. తలను సుమారు 2 సెంటీమీటర్లు కిందికి దించండి.",
            "Your face is too low. Raise your head about 2 centimeters.": "మీ ముఖం చాలా కింద ఉంది. తలను సుమారు 2 సెంటీమీటర్లు పైకి ఎత్తండి.",
            "Lighting is too low on your face. Add light in front of you.": "మీ ముఖంపై వెలుతురు తక్కువగా ఉంది. ముందు వెలుతురును పెంచండి.",
            "Lighting is good.": "వెలుతురు బాగుంది.",
        },
        "ml": {
            "FaceGuide Modern started.": "FaceGuide Modern ആരംഭിച്ചു.",
            "FaceGuide Modern stopped.": "FaceGuide Modern നിർത്തി.",
            "Camera ready. Looking for your face.": "ക്യാമറ തയ്യാറാണ്. നിങ്ങളുടെ മുഖം തിരയുന്നു.",
            "Camera could not be opened.": "ക്യാമറ തുറക്കാനായില്ല.",
            "No face detected. Face the camera and improve the light in front of you.": "മുഖം കണ്ടെത്താനായില്ല. ക്യാമറയ്ക്ക് നേരെ ഇരിക്കുക, മുന്നിലെ വെളിച്ചം കൂട്ടുക.",
            "Face position is good. Keep your head still.": "മുഖത്തിന്റെ സ്ഥാനം ശരിയാണ്. തല അനക്കാതെ വയ്ക്കുക.",
            "Your face is left of the target area. Move your head about 2 centimeters to your RIGHT.": "നിങ്ങളുടെ മുഖം ലക്ഷ്യസ്ഥാനത്തിന്റെ ഇടത്താണ്. തല ഏകദേശം 2 സെന്റിമീറ്റർ വലത്തേക്ക് നീക്കുക.",
            "Your face is right of the target area. Move your head about 2 centimeters to your LEFT.": "നിങ്ങളുടെ മുഖം ലക്ഷ്യസ്ഥാനത്തിന്റെ വലത്താണ്. തല ഏകദേശം 2 സെന്റിമീറ്റർ ഇടത്തേക്ക് നീക്കുക.",
            "Your face is too high. Lower your head about 2 centimeters.": "മുഖം വളരെ മുകളിലാണ്. തല ഏകദേശം 2 സെന്റിമീറ്റർ താഴ്ത്തുക.",
            "Your face is too low. Raise your head about 2 centimeters.": "മുഖം വളരെ താഴെയാണ്. തല ഏകദേശം 2 സെന്റിമീറ്റർ ഉയർത്തുക.",
            "Lighting is too low on your face. Add light in front of you.": "മുഖത്ത് വെളിച്ചം കുറവാണ്. മുന്നിൽ വെളിച്ചം കൂട്ടുക.",
            "Lighting is good.": "വെളിച്ചം നല്ലതാണ്.",
        },
        "mr": {
            "FaceGuide Modern started.": "FaceGuide Modern सुरू झाले.",
            "FaceGuide Modern stopped.": "FaceGuide Modern थांबवले.",
            "Camera ready. Looking for your face.": "कॅमेरा तयार आहे. तुमचा चेहरा शोधत आहे.",
            "Camera could not be opened.": "कॅमेरा उघडता आला नाही.",
            "No face detected. Face the camera and improve the light in front of you.": "चेहरा आढळला नाही. कॅमेऱ्याकडे पाहा आणि समोरील प्रकाश वाढवा.",
            "Face position is good. Keep your head still.": "चेहऱ्याची स्थिती योग्य आहे. डोके स्थिर ठेवा.",
            "Your face is left of the target area. Move your head about 2 centimeters to your RIGHT.": "तुमचा चेहरा लक्ष्य क्षेत्राच्या डावीकडे आहे. डोके सुमारे २ सेंटीमीटर उजवीकडे हलवा.",
            "Your face is right of the target area. Move your head about 2 centimeters to your LEFT.": "तुमचा चेहरा लक्ष्य क्षेत्राच्या उजवीकडे आहे. डोके सुमारे २ सेंटीमीटर डावीकडे हलवा.",
            "Your face is too high. Lower your head about 2 centimeters.": "तुमचा चेहरा खूप वर आहे. डोके सुमारे २ सेंटीमीटर खाली आणा.",
            "Your face is too low. Raise your head about 2 centimeters.": "तुमचा चेहरा खूप खाली आहे. डोके सुमारे २ सेंटीमीटर वर उचला.",
            "Lighting is too low on your face. Add light in front of you.": "चेहऱ्यावर प्रकाश कमी आहे. समोरचा प्रकाश वाढवा.",
            "Lighting is good.": "प्रकाश चांगला आहे.",
        },
        "fr": {
            "FaceGuide Modern started.": "FaceGuide Modern a démarré.",
            "FaceGuide Modern stopped.": "FaceGuide Modern est arrêté.",
            "Camera ready. Looking for your face.": "Caméra prête. Recherche de votre visage.",
            "Camera could not be opened.": "Impossible d'ouvrir la caméra.",
            "No face detected. Face the camera and improve the light in front of you.": "Aucun visage détecté. Faites face à la caméra et améliorez l'éclairage devant vous.",
            "Face position is good. Keep your head still.": "La position du visage est correcte. Gardez la tête immobile.",
            "Your face is left of the target area. Move your head about 2 centimeters to your RIGHT.": "Votre visage est à gauche de la zone cible. Déplacez votre tête d'environ 2 centimètres vers la droite.",
            "Your face is right of the target area. Move your head about 2 centimeters to your LEFT.": "Votre visage est à droite de la zone cible. Déplacez votre tête d'environ 2 centimètres vers la gauche.",
            "Your face is too high. Lower your head about 2 centimeters.": "Votre visage est trop haut. Baissez la tête d'environ 2 centimètres.",
            "Your face is too low. Raise your head about 2 centimeters.": "Votre visage est trop bas. Levez la tête d'environ 2 centimètres.",
            "Lighting is too low on your face. Add light in front of you.": "L'éclairage de votre visage est insuffisant. Ajoutez de la lumière devant vous.",
            "Lighting is good.": "L'éclairage est bon.",
        },
        "ru": {
            "FaceGuide Modern started.": "FaceGuide Modern запущен.",
            "FaceGuide Modern stopped.": "FaceGuide Modern остановлен.",
            "Camera ready. Looking for your face.": "Камера готова. Ищем ваше лицо.",
            "Camera could not be opened.": "Не удалось открыть камеру.",
            "No face detected. Face the camera and improve the light in front of you.": "Лицо не обнаружено. Повернитесь к камере и улучшите освещение перед собой.",
            "Face position is good. Keep your head still.": "Положение лица правильное. Не двигайте головой.",
            "Your face is left of the target area. Move your head about 2 centimeters to your RIGHT.": "Ваше лицо левее целевой области. Переместите голову примерно на 2 сантиметра вправо.",
            "Your face is right of the target area. Move your head about 2 centimeters to your LEFT.": "Ваше лицо правее целевой области. Переместите голову примерно на 2 сантиметра влево.",
            "Your face is too high. Lower your head about 2 centimeters.": "Ваше лицо слишком высоко. Опустите голову примерно на 2 сантиметра.",
            "Your face is too low. Raise your head about 2 centimeters.": "Ваше лицо слишком низко. Поднимите голову примерно на 2 сантиметра.",
            "Lighting is too low on your face. Add light in front of you.": "На лице недостаточно света. Добавьте освещение перед собой.",
            "Lighting is good.": "Освещение хорошее.",
        },
    }

    # A new state must be seen consistently before it is announced.
    STABLE_FRAMES = 4
    DIRECTION_REPEAT_SECONDS = 10.0
    CENTER_STABLE_SECONDS = 0.8
    DARK_THRESHOLD = 58.0
    TILT_ANGLE_THRESHOLD = 14.0
    TILT_CLEAR_THRESHOLD = 8.0
    DARK_CONFIRM_SECONDS = 2.0
    DARK_REPEAT_SECONDS = 15.0
    LIGHT_OK_THRESHOLD = 72.0

    def __init__(self):
        super().__init__()
        self.settings = self._load_settings()
        self.DIRECTION_REPEAT_SECONDS = float(self.settings.get('repeat_seconds', 10))
        self.running = False
        self.cap = None
        self.worker = None
        self.last_message = ""
        self.last_message_time = 0.0
        self.last_tone = ""
        self.last_tone_time = 0.0
        self._last_guidance_beep = 0.0
        self._candidate_state = None
        self._candidate_count = 0
        self._active_state = None
        self._active_since = 0.0
        self._last_state_announcement = 0.0
        self._dark_since = None
        self._last_dark_announcement = 0.0
        self._frame_lock = threading.Lock()
        self._latest_frame = None
        self._selfie_thread = None
        self.selfie_active = False
        self._last_tilt_state = None
        self._last_tilt_announcement = 0.0
        self._last_lighting_ok_announcement = 0.0
        self._lighting_state = None
        self._speech_priority_until = 0.0
        self._tilt_clear_since = None
        self._camera_face_detected = False
        self._camera_distance_state = "unknown"
        self._camera_lighting_state = "unknown"
        self._last_status = ""



    # Additional localized short and clock-face prompts.
    TRANSLATIONS["hi"].update({
        "Move right.": "दाईं ओर जाएँ।", "Move left.": "बाईं ओर जाएँ।",
        "Move up.": "ऊपर जाएँ।", "Move down.": "नीचे जाएँ।",
        "Face centred.": "चेहरा बीच में है।",
        "Move towards 3 o'clock, about 2 centimeters.": "लगभग 2 सेंटीमीटर 3 बजे की दिशा में जाएँ।",
        "Move towards 9 o'clock, about 2 centimeters.": "लगभग 2 सेंटीमीटर 9 बजे की दिशा में जाएँ।",
        "Move towards 6 o'clock, about 2 centimeters.": "लगभग 2 सेंटीमीटर 6 बजे की दिशा में जाएँ।",
        "Move towards 12 o'clock, about 2 centimeters.": "लगभग 2 सेंटीमीटर 12 बजे की दिशा में जाएँ।",
    })
    TRANSLATIONS["kn"].update({
        "Move right.": "ಬಲಕ್ಕೆ ಸರಿಸಿ.", "Move left.": "ಎಡಕ್ಕೆ ಸರಿಸಿ.",
        "Move up.": "ಮೇಲಕ್ಕೆ ಸರಿಸಿ.", "Move down.": "ಕೆಳಕ್ಕೆ ಸರಿಸಿ.",
        "Face centred.": "ಮುಖ ಮಧ್ಯದಲ್ಲಿದೆ.",
        "Move towards 3 o'clock, about 2 centimeters.": "ಸುಮಾರು 2 ಸೆಂಟಿಮೀಟರ್ 3 ಗಂಟೆಯ ದಿಕ್ಕಿಗೆ ಸರಿಸಿ.",
        "Move towards 9 o'clock, about 2 centimeters.": "ಸುಮಾರು 2 ಸೆಂಟಿಮೀಟರ್ 9 ಗಂಟೆಯ ದಿಕ್ಕಿಗೆ ಸರಿಸಿ.",
        "Move towards 6 o'clock, about 2 centimeters.": "ಸುಮಾರು 2 ಸೆಂಟಿಮೀಟರ್ 6 ಗಂಟೆಯ ದಿಕ್ಕಿಗೆ ಸರಿಸಿ.",
        "Move towards 12 o'clock, about 2 centimeters.": "ಸುಮಾರು 2 ಸೆಂಟಿಮೀಟರ್ 12 ಗಂಟೆಯ ದಿಕ್ಕಿಗೆ ಸರಿಸಿ.",
    })
    TRANSLATIONS["ta"].update({
        "Move right.": "வலப்புறம் நகர்த்தவும்.", "Move left.": "இடப்புறம் நகர்த்தவும்.",
        "Move up.": "மேலே நகர்த்தவும்.", "Move down.": "கீழே நகர்த்தவும்.",
        "Face centred.": "முகம் மையத்தில் உள்ளது.",
        "Move towards 3 o'clock, about 2 centimeters.": "சுமார் 2 சென்டிமீட்டர் 3 மணி திசையில் நகர்த்தவும்.",
        "Move towards 9 o'clock, about 2 centimeters.": "சுமார் 2 சென்டிமீட்டர் 9 மணி திசையில் நகர்த்தவும்.",
        "Move towards 6 o'clock, about 2 centimeters.": "சுமார் 2 சென்டிமீட்டர் 6 மணி திசையில் நகர்த்தவும்.",
        "Move towards 12 o'clock, about 2 centimeters.": "சுமார் 2 சென்டிமீட்டர் 12 மணி திசையில் நகர்த்தவும்.",
    })
    TRANSLATIONS["te"].update({
        "Move right.": "కుడివైపుకు జరపండి.", "Move left.": "ఎడమవైపుకు జరపండి.",
        "Move up.": "పైకి జరపండి.", "Move down.": "కిందికి జరపండి.",
        "Face centred.": "ముఖం మధ్యలో ఉంది.",
        "Move towards 3 o'clock, about 2 centimeters.": "సుమారు 2 సెంటీమీటర్లు 3 గంటల దిశగా జరపండి.",
        "Move towards 9 o'clock, about 2 centimeters.": "సుమారు 2 సెంటీమీటర్లు 9 గంటల దిశగా జరపండి.",
        "Move towards 6 o'clock, about 2 centimeters.": "సుమారు 2 సెంటీమీటర్లు 6 గంటల దిశగా జరపండి.",
        "Move towards 12 o'clock, about 2 centimeters.": "సుమారు 2 సెంటీమీటర్లు 12 గంటల దిశగా జరపండి.",
    })
    TRANSLATIONS["ml"].update({
        "Move right.": "വലത്തേക്ക് നീക്കുക.", "Move left.": "ഇടത്തേക്ക് നീക്കുക.",
        "Move up.": "മുകളിലേക്ക് നീക്കുക.", "Move down.": "താഴേക്ക് നീക്കുക.",
        "Face centred.": "മുഖം മധ്യത്തിലാണ്.",
        "Move towards 3 o'clock, about 2 centimeters.": "ഏകദേശം 2 സെന്റിമീറ്റർ 3 മണിയുടെ ദിശയിലേക്ക് നീക്കുക.",
        "Move towards 9 o'clock, about 2 centimeters.": "ഏകദേശം 2 സെന്റിമീറ്റർ 9 മണിയുടെ ദിശയിലേക്ക് നീക്കുക.",
        "Move towards 6 o'clock, about 2 centimeters.": "ഏകദേശം 2 സെന്റിമീറ്റർ 6 മണിയുടെ ദിശയിലേക്ക് നീക്കുക.",
        "Move towards 12 o'clock, about 2 centimeters.": "ഏകദേശം 2 സെന്റിമീറ്റർ 12 മണിയുടെ ദിശയിലേക്ക് നീക്കുക.",
    })
    TRANSLATIONS["mr"].update({
        "Move right.": "उजवीकडे जा.", "Move left.": "डावीकडे जा.",
        "Move up.": "वर जा.", "Move down.": "खाली जा.",
        "Face centred.": "चेहरा मध्यभागी आहे.",
        "Move towards 3 o'clock, about 2 centimeters.": "सुमारे २ सेंटीमीटर ३ वाजेच्या दिशेने जा.",
        "Move towards 9 o'clock, about 2 centimeters.": "सुमारे २ सेंटीमीटर ९ वाजेच्या दिशेने जा.",
        "Move towards 6 o'clock, about 2 centimeters.": "सुमारे २ सेंटीमीटर ६ वाजेच्या दिशेने जा.",
        "Move towards 12 o'clock, about 2 centimeters.": "सुमारे २ सेंटीमीटर १२ वाजेच्या दिशेने जा.",
    })
    TRANSLATIONS["fr"].update({
        "Move right.": "Déplacez-vous à droite.", "Move left.": "Déplacez-vous à gauche.",
        "Move up.": "Déplacez-vous vers le haut.", "Move down.": "Déplacez-vous vers le bas.",
        "Face centred.": "Visage centré.",
        "Move towards 3 o'clock, about 2 centimeters.": "Déplacez-vous d'environ 2 centimètres vers 3 heures.",
        "Move towards 9 o'clock, about 2 centimeters.": "Déplacez-vous d'environ 2 centimètres vers 9 heures.",
        "Move towards 6 o'clock, about 2 centimeters.": "Déplacez-vous d'environ 2 centimètres vers 6 heures.",
        "Move towards 12 o'clock, about 2 centimeters.": "Déplacez-vous d'environ 2 centimètres vers 12 heures.",
    })
    TRANSLATIONS["ru"].update({
        "Move right.": "Сместитесь вправо.", "Move left.": "Сместитесь влево.",
        "Move up.": "Сместитесь вверх.", "Move down.": "Сместитесь вниз.",
        "Face centred.": "Лицо по центру.",
        "Move towards 3 o'clock, about 2 centimeters.": "Сместитесь примерно на 2 сантиметра в направлении 3 часов.",
        "Move towards 9 o'clock, about 2 centimeters.": "Сместитесь примерно на 2 сантиметра в направлении 9 часов.",
        "Move towards 6 o'clock, about 2 centimeters.": "Сместитесь примерно на 2 сантиметра в направлении 6 часов.",
        "Move towards 12 o'clock, about 2 centimeters.": "Сместитесь примерно на 2 сантиметра в направлении 12 часов.",
    })
    def _settings_path(self):
        return os.path.join(globalVars.appArgs.configPath, self.SETTINGS_FILE)

    def _load_settings(self):
        settings = dict(self.DEFAULT_SETTINGS)
        try:
            with open(self._settings_path(), "r", encoding="utf-8") as stream:
                saved = json.load(stream)
            for key in settings:
                if key not in saved:
                    continue
                if key in ("selfie_folder", "selfie_prefix"):
                    if isinstance(saved[key], str):
                        settings[key] = saved[key]
                    continue
                allowed = (
                    [item[0] for item in self.LANGUAGES] if key == "language" else
                    ["normal", "clock"] if key == "direction" else
                    ["brief", "normal", "detailed"] if key == "verbosity" else
                    ["voice", "beeps", "voice_beeps", "silent"] if key == "feedback" else
                    ["low", "medium", "high"] if key == "sensitivity" else
                    [5, 8, 10, 15, 20] if key == "repeat_seconds" else
                    [True, False]
                )
                if saved[key] in allowed:
                    settings[key] = saved[key]
        except Exception:
            pass
        return settings

    def _save_settings(self, settings):
        try:
            os.makedirs(globalVars.appArgs.configPath, exist_ok=True)
            with open(self._settings_path(), "w", encoding="utf-8") as stream:
                json.dump(settings, stream, ensure_ascii=False, indent=2)
            self.settings = settings
            self.DIRECTION_REPEAT_SECONDS = float(settings["repeat_seconds"])
            return True
        except Exception:
            return False

    def _translate(self, message):
        settings = getattr(self, "settings", self.DEFAULT_SETTINGS)
        language = settings.get("language", "en")
        direction = settings.get("direction", "normal")
        verbosity = settings.get("verbosity", "normal")

        # Select a concise phrase before translation so brief mode is localized too.
        brief = {
            "Your face is left of the target area. Move your head about 2 centimeters to your RIGHT.": "Move right.",
            "Your face is right of the target area. Move your head about 2 centimeters to your LEFT.": "Move left.",
            "Your face is too high. Lower your head about 2 centimeters.": "Move down.",
            "Your face is too low. Raise your head about 2 centimeters.": "Move up.",
            "Face position is good. Keep your head still.": "Face centred.",
        }
        source = brief.get(message, message) if verbosity == "brief" else message
        if direction == "clock":
            clock_map = {
                "Your face is left of the target area. Move your head about 2 centimeters to your RIGHT.": "Move towards 3 o'clock, about 2 centimeters.",
                "Your face is left of the target area. Move your head about 2 centimeters to your LEFT.": "Move towards 9 o'clock, about 2 centimeters.",
                "Your face is right of the target area. Move your head about 2 centimeters to your LEFT.": "Move towards 9 o'clock, about 2 centimeters.",
                "Your face is right of the target area. Move your head about 2 centimeters to your RIGHT.": "Move towards 3 o'clock, about 2 centimeters.",
                "Your face is too high. Lower your head about 2 centimeters.": "Move towards 6 o'clock, about 2 centimeters.",
                "Your face is too low. Raise your head about 2 centimeters.": "Move towards 12 o'clock, about 2 centimeters.",
                "Move right.": "Move towards 3 o'clock.",
                "Move left.": "Move towards 9 o'clock.",
                "Move down.": "Move towards 6 o'clock.",
                "Move up.": "Move towards 12 o'clock.",
            }
            source = clock_map.get(source, source)

        if language == "en":
            return source
        # Clock-face phrases are intentionally localized separately; if a phrase
        # is not in a locale dictionary, fall back to the normal translated direction.
        localized = self.TRANSLATIONS.get(language, {}).get(source)
        if localized:
            return localized
        return self.TRANSLATIONS.get(language, {}).get(message, source)

    def script_settings(self, gesture):
        """Open Settings on NVDA's GUI thread."""
        import wx
        wx.CallAfter(self._open_settings_dialog)

    def _open_settings_dialog(self):
        import wx
        settings = self._load_settings()
        self.settings = settings
        dialog = wx.Dialog(gui.mainFrame, title="FaceGuide Modern Settings", size=(720, 700))
        panel = wx.ScrolledWindow(dialog)
        panel.SetScrollRate(0, 12)
        root = wx.BoxSizer(wx.VERTICAL)
        intro = wx.StaticText(panel, label="Configure FaceGuide Modern. Changes are saved when you activate Save.")
        root.Add(intro, 0, wx.ALL, 10)
        grid = wx.FlexGridSizer(cols=2, vgap=10, hgap=12)
        grid.AddGrowableCol(1, 1)

        def add_choice(label, options, selected):
            grid.Add(wx.StaticText(panel, label=label), 0, wx.ALIGN_CENTER_VERTICAL)
            control = wx.Choice(panel, choices=[item[1] for item in options])
            keys = [item[0] for item in options]
            control.SetSelection(keys.index(selected) if selected in keys else 0)
            grid.Add(control, 1, wx.EXPAND)
            return control

        lang = add_choice("Language", self.LANGUAGES, settings["language"])
        direction = add_choice("Direction style", [("normal", "Normal: left, right, up, down"), ("clock", "Clock face: 3, 9, 12, 6 o'clock")], settings["direction"])
        verbosity = add_choice("Verbosity", [("brief", "Brief"), ("normal", "Normal"), ("detailed", "Detailed")], settings["verbosity"])
        feedback = add_choice("Feedback", [("voice", "Voice only"), ("beeps", "Beep only"), ("voice_beeps", "Voice and beeps"), ("silent", "Silent")], settings["feedback"])
        sensitivity = add_choice("Guidance sensitivity", [("low", "Low"), ("medium", "Medium"), ("high", "High")], settings["sensitivity"])
        repeat = add_choice("Repeat spoken guidance", [(5, "5 seconds"), (8, "8 seconds"), (10, "10 seconds"), (15, "15 seconds"), (20, "20 seconds")], settings["repeat_seconds"])
        mirror = wx.CheckBox(panel, label="Interpret camera as mirrored selfie view")
        mirror.SetValue(bool(settings["mirror"]))
        root.Add(grid, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 12)
        root.Add(mirror, 0, wx.ALL, 12)

        selfie_box = wx.StaticBoxSizer(wx.VERTICAL, panel, "Selfie Capture - Saving Options")
        folder_label = wx.StaticText(panel, label="Save selfies in this folder")
        selfie_box.Add(folder_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
        folder_row = wx.BoxSizer(wx.HORIZONTAL)
        selfie_folder = wx.TextCtrl(panel, value=settings.get("selfie_folder", ""))
        browse_folder = wx.Button(panel, label="Browse...")
        folder_row.Add(selfie_folder, 1, wx.RIGHT, 6)
        folder_row.Add(browse_folder, 0)
        selfie_box.Add(folder_row, 0, wx.EXPAND | wx.ALL, 8)

        prefix_label = wx.StaticText(panel, label="Filename prefix")
        selfie_box.Add(prefix_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
        selfie_prefix = wx.TextCtrl(panel, value=settings.get("selfie_prefix", "FaceGuide_Selfie"))
        selfie_box.Add(selfie_prefix, 0, wx.EXPAND | wx.ALL, 8)

        filename_help = wx.StaticText(
            panel,
            label="The date and time are added automatically. Example: FaceGuide_Selfie_2026-11-28_22-30-15.jpg"
        )
        filename_help.Wrap(660)
        selfie_box.Add(filename_help, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
        root.Add(selfie_box, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 12)

        def browse_selfie_folder(event):
            current = selfie_folder.GetValue().strip()
            if not current:
                current = os.path.join(os.path.expanduser("~"), "Pictures", "FaceGuide Selfies")
            picker = wx.DirDialog(
                dialog,
                "Choose where FaceGuide should save selfies",
                defaultPath=current,
                style=wx.DD_DEFAULT_STYLE | wx.DD_DIR_MUST_EXIST,
            )
            try:
                if picker.ShowModal() == wx.ID_OK:
                    selfie_folder.SetValue(picker.GetPath())
            finally:
                picker.Destroy()
        browse_folder.Bind(wx.EVT_BUTTON, browse_selfie_folder)

        help_text = wx.StaticText(panel, label="Keyboard shortcuts can be changed in NVDA: open NVDA menu > Preferences > Input gestures, expand FaceGuide Modern, select a command and add your preferred gesture.")
        help_text.Wrap(540)
        root.Add(help_text, 0, wx.ALL, 12)

        buttons = wx.BoxSizer(wx.HORIZONTAL)
        tutorial_btn = wx.Button(panel, label="Getting Started Tutorial")
        gestures_btn = wx.Button(panel, label="Shortcut Help")
        community_btn = wx.Button(panel, label="Community & Feedback")
        buttons.Add(tutorial_btn, 0, wx.RIGHT, 6)
        buttons.Add(gestures_btn, 0, wx.RIGHT, 6)
        buttons.Add(community_btn, 0)
        root.Add(buttons, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)
        save_btn = wx.Button(panel, wx.ID_OK, "Save")
        cancel_btn = wx.Button(panel, wx.ID_CANCEL, "Cancel")
        bottom = wx.StdDialogButtonSizer()
        bottom.AddButton(save_btn)
        bottom.AddButton(cancel_btn)
        bottom.Realize()
        root.Add(bottom, 0, wx.EXPAND | wx.ALL, 10)
        panel.SetSizer(root)
        outer = wx.BoxSizer(wx.VERTICAL)
        outer.Add(panel, 1, wx.EXPAND)
        dialog.SetSizer(outer)
        dialog.Layout()
        dialog.SetEscapeId(wx.ID_CANCEL)

        def show_tutorial(event):
            # Settings is modal. Close it first, then open the modeless tutorial
            # on the next GUI event so the tutorial remains usable.
            dialog.EndModal(wx.ID_CANCEL)
            wx.CallAfter(self._open_guided_tutorial)
        def show_gestures(event):
            wx.MessageBox(help_text.GetLabel(), "Customise Keyboard Shortcuts", wx.OK | wx.ICON_INFORMATION, dialog)
        def show_community(event):
            dlg = wx.Dialog(dialog, title="Community & Feedback Centre", size=(560, 500))
            s = wx.BoxSizer(wx.VERTICAL)
            intro = wx.StaticText(
                dlg,
                label=(
                    "Open Gmail or Outlook if you are signed in. If you are not signed in, "
                    "sign in first, then return here and copy the ready-to-send email details. "
                    "FaceGuide cannot sign in to an account or configure a Windows email app."
                ),
            )
            intro.Wrap(520)
            s.Add(intro, 0, wx.ALL, 10)

            project_url = "https://github.com/rajathtirumangalam/faceGuide-modern"
            feedback_email = "rajathtirumangalam@gmail.com"
            cc_email = "admin@rajathtirumangalam.com"
            subject = "Feedback on FaceGuide Modern"
            body = "Hello,\n\nI would like to share feedback about FaceGuide Modern.\n\n"
            email_template = (
                "To: " + feedback_email + "\n"
                + "CC: " + cc_email + "\n"
                + "Subject: " + subject + "\n\n"
                + body
            )

            def finish_action():
                dlg.EndModal(wx.ID_CANCEL)

            def open_link(url, success_message):
                try:
                    opened = webbrowser.open(url)
                    if opened:
                        ui.message(success_message)
                    else:
                        ui.message("Windows could not open the link. You can copy the project link from this window's options.")
                except Exception as e:
                    ui.message("Could not open the link: %s" % e)
                finish_action()

            def copy_text(value, success_message):
                try:
                    if wx.TheClipboard.Open():
                        try:
                            wx.TheClipboard.SetData(wx.TextDataObject(value))
                        finally:
                            wx.TheClipboard.Close()
                        ui.message(success_message)
                    else:
                        ui.message("The clipboard is currently unavailable.")
                except Exception as e:
                    ui.message("Could not copy to clipboard: %s" % e)
                finish_action()

            from urllib.parse import quote
            gmail_url = (
                "https://mail.google.com/mail/?view=cm&fs=1"
                + "&to=" + quote(feedback_email)
                + "&cc=" + quote(cc_email)
                + "&su=" + quote(subject)
                + "&body=" + quote(body)
            )
            outlook_url = (
                "https://outlook.office.com/mail/deeplink/compose?"
                + "to=" + quote(feedback_email)
                + "&cc=" + quote(cc_email)
                + "&subject=" + quote(subject)
                + "&body=" + quote(body)
            )

            actions = [
                ("Support FaceGuide on GitHub (open Star button)",
                 lambda: open_link(project_url, "GitHub opened. Sign in if needed, then activate the Star button to support FaceGuide.")),
                ("Open Gmail (sign in first)",
                 lambda: open_link(gmail_url, "Gmail opened. Sign in if requested. If compose does not appear, return here and copy the email details.")),
                ("Open Outlook on the web (sign in first)",
                 lambda: open_link(outlook_url, "Outlook opened. Sign in if requested. If compose does not appear, return here and copy the email details.")),
                ("Copy complete feedback email (To, CC, subject and message)",
                 lambda: copy_text(email_template, "Complete feedback email copied. Paste it into any email service or application.")),
                ("Copy feedback email address",
                 lambda: copy_text(feedback_email, "Feedback email address copied.")),
                ("Copy FaceGuide project link to share",
                 lambda: copy_text(project_url, "FaceGuide project link copied. You can now paste it into a message.")),
            ]
            for label, callback in actions:
                b = wx.Button(dlg, label=label)
                b.Bind(wx.EVT_BUTTON, lambda evt, cb=callback: cb())
                s.Add(b, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 6)
            close = wx.Button(dlg, wx.ID_CANCEL, "Close")
            s.Add(close, 0, wx.ALIGN_RIGHT | wx.ALL, 8)
            dlg.SetSizer(s)
            dlg.Layout()
            dlg.CentreOnParent()
            dlg.ShowModal()
            dlg.Destroy()
        tutorial_btn.Bind(wx.EVT_BUTTON, show_tutorial)
        gestures_btn.Bind(wx.EVT_BUTTON, show_gestures)
        community_btn.Bind(wx.EVT_BUTTON, show_community)

        if dialog.ShowModal() == wx.ID_OK:
            settings = {
                "language": self.LANGUAGES[lang.GetSelection()][0],
                "direction": ["normal", "clock"][direction.GetSelection()],
                "verbosity": ["brief", "normal", "detailed"][verbosity.GetSelection()],
                "feedback": ["voice", "beeps", "voice_beeps", "silent"][feedback.GetSelection()],
                "sensitivity": ["low", "medium", "high"][sensitivity.GetSelection()],
                "repeat_seconds": [5, 8, 10, 15, 20][repeat.GetSelection()],
                "mirror": mirror.GetValue(),
                "selfie_folder": selfie_folder.GetValue().strip(),
                "selfie_prefix": selfie_prefix.GetValue().strip() or "FaceGuide_Selfie",
            }
            if self._save_settings(settings):
                ui.message("FaceGuide Modern settings saved.")
            else:
                ui.message("Could not save FaceGuide Modern settings.")
        dialog.Destroy()

    def script_tutorial(self, gesture):
        """Launch the guided, audio-led tutorial."""
        import wx
        wx.CallAfter(self._open_guided_tutorial)

    def _open_guided_tutorial(self):
        """Interactive tutorial: announce a command, explain it, and let the user try it."""
        import wx

        # A modeless wx dialog must be retained; otherwise Python may garbage-collect
        # it as soon as this method returns, taking its controls with it.
        existing = getattr(self, "_tutorial_dialog", None)
        if existing is not None:
            try:
                if existing.IsShown():
                    existing.Raise()
                    existing.SetFocus()
                    return
            except Exception:
                self._tutorial_dialog = None

        lessons = [
            {
                "title": "Lesson 1 of 6: Start and stop FaceGuide",
                "command": "NVDA+Alt+G",
                "purpose": "Starts FaceGuide and activates camera-based positioning guidance. Press it again to stop FaceGuide.",
                "try": "Press NVDA+Alt+G now to start FaceGuide. Wait for its first camera guidance message. Press NVDA+Alt+G again to stop it, then return here and choose Next.",
                "tip": "If the camera does not start, check that it is connected and not being used by another application."
            },
            {
                "title": "Lesson 2 of 6: Check FaceGuide status",
                "command": "NVDA+Alt+Shift+G",
                "purpose": "Announces whether FaceGuide is running and reports its current detection status.",
                "try": "Press NVDA+Alt+Shift+G now. Listen to the status announcement, then return here and choose Next.",
                "tip": "This is useful when you are unsure whether FaceGuide is active."
            },
            {
                "title": "Lesson 3 of 6: Open Settings",
                "command": "NVDA+Alt+Shift+S",
                "purpose": "Opens the FaceGuide Settings panel. You can change language, direction style, verbosity, feedback, sensitivity, repeat interval and mirror mode.",
                "try": "Press NVDA+Alt+Shift+S to open Settings. Explore the choices with Tab and Shift+Tab. Use the arrow keys inside a choice list. Press Escape to close without saving, then return here.",
                "tip": "To keep changes, activate Save. To discard them, activate Cancel."
            },
            {
                "title": "Lesson 4 of 6: Capture a selfie",
                "command": "NVDA+Alt+Shift+C or NVDA+Alt+Shift+P",
                "purpose": "Triggers the existing selfie capture function.",
                "try": "When FaceGuide is running and the camera is available, try one of these commands. Follow any spoken confirmation, then return here.",
                "tip": "Selfie capture depends on camera availability and the existing capture feature."
            },
            {
                "title": "Lesson 5 of 6: Open the tutorial again",
                "command": "NVDA+Alt+Shift+T",
                "purpose": "Opens this guided tutorial. You can restart it at any time from the Restart Tutorial button.",
                "try": "You are already using the tutorial. Try the Repeat button to hear this lesson again. You can also choose Restart Tutorial to return to the first lesson.",
                "tip": "The tutorial window is modeless so you can try the other FaceGuide commands while it remains open."
            },
            {
                "title": "Lesson 6 of 6: Community and feedback",
                "command": "NVDA+Alt+Shift+F",
                "purpose": "Opens the Community and Feedback options, including GitHub, developer contact and sharing.",
                "try": "Press NVDA+Alt+Shift+F to open the Community and Feedback window. Close that window and return here.",
                "tip": "You can use the developer contact option to send feedback or report a problem."
            },
        ]

        state = {"index": 0}
        dlg = wx.Dialog(
            gui.mainFrame,
            title="FaceGuide Modern - Guided Audio Tutorial",
            size=(650, 470),
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        panel = wx.Panel(dlg)
        outer = wx.BoxSizer(wx.VERTICAL)

        heading = wx.StaticText(panel, label="")
        heading.SetName("Tutorial lesson")
        outer.Add(heading, 0, wx.ALL, 12)

        command_label = wx.StaticText(panel, label="")
        command_label.SetName("Keyboard command")
        outer.Add(command_label, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 12)

        purpose = wx.TextCtrl(
            panel, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH2
        )
        purpose.SetMinSize((-1, 75))
        outer.Add(purpose, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 12)

        try_text = wx.TextCtrl(
            panel, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH2
        )
        try_text.SetMinSize((-1, 100))
        outer.Add(try_text, 1, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 12)

        tip = wx.StaticText(panel, label="")
        tip.Wrap(600)
        outer.Add(tip, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 12)

        buttons = wx.BoxSizer(wx.HORIZONTAL)
        repeat_btn = wx.Button(panel, label="Repeat")
        restart_btn = wx.Button(panel, label="Restart Tutorial (Alt+R)")
        prev_btn = wx.Button(panel, label="Previous Lesson (Alt+P)")
        next_btn = wx.Button(panel, label="Next Lesson (Alt+N)")
        close_btn = wx.Button(panel, wx.ID_CLOSE, "Close")
        for btn in (repeat_btn, restart_btn, prev_btn, next_btn, close_btn):
            buttons.Add(btn, 0, wx.RIGHT, 6)
        outer.Add(buttons, 0, wx.ALL, 10)
        panel.SetSizer(outer)
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(panel, 1, wx.EXPAND)
        dlg.SetSizer(root)

        def announce_current():
            lesson = lessons[state["index"]]
            heading.SetLabel(lesson["title"])
            command_label.SetLabel("Keyboard command: " + lesson["command"])
            purpose.SetValue(lesson["purpose"])
            try_text.SetValue("YOUR TURN\n" + lesson["try"])
            tip.SetLabel("TIP: " + lesson["tip"])
            prev_btn.Enable(state["index"] > 0)
            next_btn.SetLabel("Finish Tutorial (Alt+N)" if state["index"] == len(lessons) - 1 else "Next Lesson (Alt+N)")
            dlg.Layout()
            # Spoken tutorial: command, purpose, then the user's practice instruction.
            ui.message(lesson["title"] + ". Keyboard command: " + lesson["command"] + ". " +
                       lesson["purpose"] + " " + lesson["try"] + " " + lesson["tip"])

        def repeat(event):
            announce_current()

        def restart(event):
            state["index"] = 0
            announce_current()

        def previous(event):
            if state["index"] > 0:
                state["index"] -= 1
                announce_current()

        def next_lesson(event):
            if state["index"] < len(lessons) - 1:
                state["index"] += 1
                announce_current()
            else:
                ui.message("You have completed the FaceGuide Modern guided tutorial. You can restart it whenever you need.")
                dlg.Close()

        repeat_btn.Bind(wx.EVT_BUTTON, repeat)
        restart_btn.Bind(wx.EVT_BUTTON, restart)
        prev_btn.Bind(wx.EVT_BUTTON, previous)
        next_btn.Bind(wx.EVT_BUTTON, next_lesson)

        # Window-level accelerators work regardless of which tutorial control
        # currently has keyboard focus.
        next_id = wx.NewIdRef()
        previous_id = wx.NewIdRef()
        restart_id = wx.NewIdRef()
        dlg.SetAcceleratorTable(wx.AcceleratorTable([
            (wx.ACCEL_ALT, ord("N"), next_id),
            (wx.ACCEL_ALT, ord("P"), previous_id),
            (wx.ACCEL_ALT, ord("R"), restart_id),
        ]))
        dlg.Bind(wx.EVT_MENU, next_lesson, id=next_id)
        dlg.Bind(wx.EVT_MENU, previous, id=previous_id)
        dlg.Bind(wx.EVT_MENU, restart, id=restart_id)

        def on_tutorial_close(event):
            # Let wx close the modeless dialog normally, and release our
            # strong reference so a later shortcut can open a fresh tutorial.
            self._tutorial_dialog = None
            event.Skip()

        close_btn.Bind(wx.EVT_BUTTON, lambda event: dlg.Close())
        dlg.Bind(wx.EVT_CLOSE, on_tutorial_close)
        dlg.Centre()
        announce_current()
        # Keep a strong reference so the modeless window survives after this
        # method returns and users can try commands without losing navigation.
        self._tutorial_dialog = dlg
        # Modeless: users can invoke the taught NVDA gestures while this window stays open.
        dlg.Show()
        dlg.Raise()
        next_btn.SetFocus()

    def script_community(self, gesture):
        import wx
        wx.CallAfter(self._open_community_dialog)

    def _open_community_dialog(self):
        import wx
        wx.MessageBox(
            "Use FaceGuide Modern Settings > Community & Feedback to star the GitHub project, send feedback or share the add-on.",
            "Community & Feedback", wx.OK | wx.ICON_INFORMATION, gui.mainFrame
        )

    def terminate(self):
        self.stop(silent=True)
        super().terminate()

    def speak(self, message, force=False):
        now = time.monotonic()
        if force or message != self.last_message or now - self.last_message_time >= 2.0:
            self.last_message = message
            self.last_message_time = now
            if self.settings.get("feedback", "voice_beeps") != "silent" and self.settings.get("feedback", "voice_beeps") != "beeps":
                ui.message(self._translate(message))

    def play_guidance_tone(self, direction):
        now = time.monotonic()
        if direction == self.last_tone and now - self.last_tone_time < 0.15:
            return
        self.last_tone = direction
        self.last_tone_time = now
        if getattr(self, "settings", {}).get("feedback", "voice_beeps") not in ("beeps", "voice_beeps"):
            return
        try:
            frequencies = {
                "left": (520, 90), "right": (900, 90),
                "up": (1100, 120), "down": (380, 120),
                "closer": (760, 70), "farther": (600, 70),
                "center": (1200, 140),
            }
            if direction in frequencies:
                tones.beep(*frequencies[direction])
        except Exception:
            pass

    def start(self):
        if self.running:
            self.speak("FaceGuide Modern is already running.", force=True)
            return
        self.running = True
        self._candidate_state = None
        self._candidate_count = 0
        self._active_state = None
        self._dark_since = None
        self.speak("FaceGuide Modern started.", force=True)
        try:
            tones.beep(880, 80)
        except Exception:
            pass
        self.worker = threading.Thread(target=self.camera_loop, name="FaceGuideModernCamera", daemon=True)
        self.worker.start()

    def stop(self, silent=False):
        self.running = False
        self._camera_face_detected = False
        if self.cap is not None:
            try:
                self.cap.release()
            except Exception:
                pass
            self.cap = None
        if not silent:
            self.speak("FaceGuide Modern stopped.", force=True)
            try:
                tones.beep(440, 80)
            except Exception:
                pass

    def _classify_position(self, center_x, center_y, width, height, face_ratio, face_width=None):
        """Return one actionable correction, prioritising distance independently of alignment."""
        nx = center_x / float(width)
        ny = center_y / float(height)
        previous = self._active_state
        sensitivity = getattr(self, "settings", self.DEFAULT_SETTINGS).get("sensitivity", "medium")
        low, high = (0.26, 0.74) if sensitivity == "low" else ((0.34, 0.66) if sensitivity == "high" else (0.30, 0.70))
        width_ratio = (face_width / float(width)) if face_width is not None else (face_ratio ** 0.5)

        # Use face width, rather than area alone, as a more stable rough distance proxy.
        # These are camera-relative estimates, not physical distance measurements.
        if previous == "closer" and width_ratio < 0.22:
            return "closer", "Your face is small in the camera view. Move about 5 centimeters closer."
        if previous == "farther" and width_ratio > 0.40:
            return "farther", "Your face is large in the camera view. Move about 5 centimeters away."
        if width_ratio < 0.16:
            return "closer", "Your face is small in the camera view. Move about 5 centimeters closer."
        if width_ratio > 0.48:
            return "farther", "Your face is large in the camera view. Move about 5 centimeters away."

        # State names now describe the direction the user must MOVE, so the
        # directional beep and spoken instruction cannot contradict one another.
        mirror = getattr(self, "settings", self.DEFAULT_SETTINGS).get("mirror", True)
        move_right_for_left_face = bool(mirror)

        if previous == ("right" if move_right_for_left_face else "left") and nx < 0.40:
            direction = "right" if move_right_for_left_face else "left"
            word = "RIGHT" if direction == "right" else "LEFT"
            return direction, "Your face is left of the target area. Move your head about 2 centimeters to your " + word + "."
        if previous == ("left" if move_right_for_left_face else "right") and nx > 0.60:
            direction = "left" if move_right_for_left_face else "right"
            word = "LEFT" if direction == "left" else "RIGHT"
            return direction, "Your face is right of the target area. Move your head about 2 centimeters to your " + word + "."
        if nx < low:
            direction = "right" if move_right_for_left_face else "left"
            word = "RIGHT" if direction == "right" else "LEFT"
            return direction, "Your face is left of the target area. Move your head about 2 centimeters to your " + word + "."
        if nx > high:
            direction = "left" if move_right_for_left_face else "right"
            word = "LEFT" if direction == "left" else "RIGHT"
            return direction, "Your face is right of the target area. Move your head about 2 centimeters to your " + word + "."

        # Vertical states also describe the movement the user should make.
        if previous == "down" and ny < 0.40:
            return "down", "Your face is too high. Lower your head about 2 centimeters."
        if previous == "up" and ny > 0.60:
            return "up", "Your face is too low. Raise your head about 2 centimeters."
        if ny < low:
            return "down", "Your face is too high. Lower your head about 2 centimeters."
        if ny > high:
            return "up", "Your face is too low. Raise your head about 2 centimeters."
        return "center", "Face position is good. Keep your head still."

    def _detect_tilt(self, gray, face_rect):
        """Return roll tilt in degrees when both eyes can be detected."""
        try:
            x, y, w, h = face_rect
            eye_path = os.path.join(BASE, "faceGuide_data", "haarcascade_eye.xml")
            if not os.path.exists(eye_path):
                eye_path = os.path.join(os.path.dirname(cv2.__file__), "data", "haarcascade_eye.xml")
            eyes_detector = getattr(self, "_eyes_detector", None)
            if eyes_detector is None:
                eyes_detector = cv2.CascadeClassifier(eye_path)
                self._eyes_detector = eyes_detector
            if eyes_detector.empty():
                return None
            face_gray = gray[y:y+h, x:x+w]
            eyes = eyes_detector.detectMultiScale(face_gray, scaleFactor=1.1, minNeighbors=5, minSize=(12, 12))
            # Keep eyes in the upper half and use the two most horizontally separated.
            eyes = [(ex, ey, ew, eh) for ex, ey, ew, eh in eyes if ey < h * 0.65]
            if len(eyes) < 2:
                return None
            eyes = sorted(eyes, key=lambda e: e[0])
            left_eye, right_eye = eyes[0], eyes[-1]
            lx, ly = left_eye[0] + left_eye[2] / 2.0, left_eye[1] + left_eye[3] / 2.0
            rx, ry = right_eye[0] + right_eye[2] / 2.0, right_eye[1] + right_eye[3] / 2.0
            if rx <= lx:
                return None
            return float(__import__("math").degrees(__import__("math").atan2(ry - ly, rx - lx)))
        except Exception:
            return None

    def _announce_tilt_if_needed(self, angle):
        """Announce persistent tilt; tolerate brief eye-detector failures."""
        now = time.monotonic()
        if angle is None:
            # Do not forget a tilt after a single frame where the eyes are missed.
            if self._tilt_clear_since is not None and now - self._tilt_clear_since >= 1.5:
                self._last_tilt_state = None
            return
        if abs(angle) < self.TILT_CLEAR_THRESHOLD:
            if self._tilt_clear_since is None:
                self._tilt_clear_since = now
            if now - self._tilt_clear_since >= 1.0:
                self._last_tilt_state = None
            return
        self._tilt_clear_since = None
        if abs(angle) < self.TILT_ANGLE_THRESHOLD:
            return
        # Eye coordinates are measured in the unflipped camera frame.
        # Mirror mode reverses the user's anatomical left/right interpretation.
        mirror_view = bool(self.settings.get("mirror", self.DEFAULT_SETTINGS["mirror"]))
        interpreted_angle = -angle if mirror_view else angle
        state = "tilt_right" if interpreted_angle > 0 else "tilt_left"
        if state != self._last_tilt_state or now - self._last_tilt_announcement >= 15.0:
            if interpreted_angle > 0:
                self.speak("Your head is tilted to the right. To straighten it, raise your right ear slightly. Move slowly.")
            else:
                self.speak("Your head is tilted to the left. To straighten it, raise your left ear slightly. Move slowly.")
            self._last_tilt_state = state
            self._last_tilt_announcement = now

    def _update_guidance(self, state, message, announce=True):
        now = time.monotonic()
        if state == self._candidate_state:
            self._candidate_count += 1
        else:
            self._candidate_state = state
            self._candidate_count = 1

        if self._candidate_count < self.STABLE_FRAMES:
            return

        changed = state != self._active_state
        if changed:
            self._active_state = state
            self._active_since = now
            # Only announce centered after it remains stable briefly.
            if state == "center":
                self._last_state_announcement = 0.0
                return
            self._last_state_announcement = now
            if announce and now >= self._speech_priority_until:
                self.speak(message)
            if state == "center":
                self._last_guidance_beep = 0.0
            else:
                self.play_guidance_tone(state)
                self._last_guidance_beep = now
            return

        if state == "center":
            if now - self._active_since >= self.CENTER_STABLE_SECONDS and self._last_state_announcement == 0.0:
                self.speak("Face position is good. Keep your head still.")
                self.play_guidance_tone("center")
                self._last_state_announcement = now
            return

        # Reversing-style feedback: slower while well outside the target, faster
        # as the face approaches the acceptable region. The state classifier's
        # hysteresis keeps the beeps from flickering at the boundary.
        interval = 0.70
        if state in ("left", "right"):
            nx_error = abs((self._latest_face_nx if hasattr(self, "_latest_face_nx") else 0.0) - 0.5)
            interval = 0.70 if nx_error >= 0.20 else (0.45 if nx_error >= 0.12 else 0.28)
        elif state in ("up", "down"):
            ny_error = abs((self._latest_face_ny if hasattr(self, "_latest_face_ny") else 0.0) - 0.5)
            interval = 0.70 if ny_error >= 0.20 else (0.45 if ny_error >= 0.12 else 0.28)
        elif state in ("closer", "farther"):
            interval = 0.55
        if now - self._last_guidance_beep >= interval:
            self.play_guidance_tone(state)
            self._last_guidance_beep = now
        if now - self._last_state_announcement >= self.DIRECTION_REPEAT_SECONDS:
            if now >= self._speech_priority_until:
                self.speak(message)
            self._last_state_announcement = now

    def _check_lighting(self, face_gray, announce_recovery=True):
        """Return current lighting state and announce only meaningful state changes."""
        now = time.monotonic()
        if face_gray is None or face_gray.size == 0:
            return self._lighting_state
        brightness = float(face_gray.mean())
        if brightness < self.DARK_THRESHOLD:
            if self._dark_since is None:
                self._dark_since = now
            if now - self._dark_since >= self.DARK_CONFIRM_SECONDS:
                if self._lighting_state != "dark" or now - self._last_dark_announcement >= self.DARK_REPEAT_SECONDS:
                    self.speak("Lighting is too low on your face. Add light in front of you.")
                    self._speech_priority_until = now + 2.5
                    self._last_dark_announcement = now
                self._lighting_state = "dark"
                self._camera_lighting_state = "too dark"
        elif brightness >= self.LIGHT_OK_THRESHOLD:
            self._dark_since = None
            if self._lighting_state != "good":
                self._lighting_state = "good"
                self._camera_lighting_state = "good"
                if announce_recovery:
                    self.speak("Lighting is good.")
                    self._speech_priority_until = now + 2.0
                self._last_lighting_ok_announcement = now
        else:
            # In the middle band, preserve the previous state to prevent chatter.
            self._dark_since = None
        return self._lighting_state

    def _detect_faces_with_fallback(self, gray, primary_detector, fallback_detectors):
        """Try equalised and raw frames, then alternate cascades only if needed."""
        equalized = cv2.equalizeHist(gray)
        for image in (equalized, gray):
            faces = primary_detector.detectMultiScale(image, scaleFactor=1.05, minNeighbors=4, minSize=(40, 40))
            if len(faces):
                return faces
        for detector in fallback_detectors:
            if detector is None or detector.empty():
                continue
            faces = detector.detectMultiScale(equalized, scaleFactor=1.08, minNeighbors=4, minSize=(40, 40))
            if len(faces):
                return faces
        return ()

    def camera_loop(self):
        cap = None
        try:
            cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
            self.cap = cap
            if not cap.isOpened():
                self.speak("Camera could not be opened.", force=True)
                return

            cascade_path = os.path.join(BASE, "faceGuide_data", "haarcascade_frontalface_default.xml")
            if not os.path.exists(cascade_path):
                cascade_path = os.path.join(os.path.dirname(cv2.__file__), "data", "haarcascade_frontalface_default.xml")
            detector = cv2.CascadeClassifier(cascade_path)
            alt_path = os.path.join(BASE, "faceGuide_data", "haarcascade_frontalface_alt2.xml")
            fallback_detector = cv2.CascadeClassifier(alt_path) if os.path.exists(alt_path) else None
            if detector.empty():
                self.speak("Face detector could not be loaded.", force=True)
                return

            self.speak("Camera ready. Looking for your face.", force=True)
            no_face_since = None
            no_face_announced = False

            while self.running:
                ok, frame = cap.read()
                if not ok or frame is None:
                    time.sleep(0.25)
                    continue

                with self._frame_lock:
                    self._latest_frame = frame.copy()

                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                faces = self._detect_faces_with_fallback(gray, detector, (fallback_detector,))
                height, width = gray.shape[:2]

                if len(faces) == 0:
                    self._camera_face_detected = False
                    self._camera_distance_state = "unknown"
                    now = time.monotonic()
                    if no_face_since is None:
                        no_face_since = now
                    if not self.selfie_active and now - no_face_since >= 2.5 and not no_face_announced:
                        self.speak("No face detected. Face the camera and improve the light in front of you.")
                        no_face_announced = True
                    self._candidate_state = None
                    self._candidate_count = 0
                    time.sleep(0.12)
                    continue

                no_face_since = None
                no_face_announced = False
                self._camera_face_detected = True
                x, y, face_width, face_height = max(faces, key=lambda face: int(face[2]) * int(face[3]))
                center_x = x + face_width / 2.0
                center_y = y + face_height / 2.0
                face_ratio = (face_width * face_height) / float(width * height)
                face_gray = gray[y:y + face_height, x:x + face_width]
                self._latest_face_nx = center_x / float(width)
                self._latest_face_ny = center_y / float(height)
                # Selfie mode runs its own lighting and framing checks.
                if not self.selfie_active:
                    previous_lighting = self._lighting_state
                    self._check_lighting(face_gray)
                    lighting_changed = self._lighting_state != previous_lighting
                    tilt_angle = self._detect_tilt(gray, (x, y, face_width, face_height))
                    if not lighting_changed and time.monotonic() >= self._speech_priority_until:
                        self._announce_tilt_if_needed(tilt_angle)
                    state, message = self._classify_position(center_x, center_y, width, height, face_ratio, face_width)
                    self._camera_distance_state = state if state in ("closer", "farther") else "acceptable"
                    self._update_guidance(state, message, announce=not lighting_changed)
                time.sleep(0.12)

        except Exception:
            self.speak("FaceGuide Modern encountered a camera error.", force=True)
        finally:
            if cap is not None:
                try:
                    cap.release()
                except Exception:
                    pass
            self.cap = None
            self.running = False

    def script_toggle(self, gesture):
        if self.running:
            self.stop()
        else:
            self.start()


    def script_capture_selfie(self, gesture):
        """Start an accessible smile-and-steady selfie flow without blocking NVDA."""
        if self._selfie_thread is not None and self._selfie_thread.is_alive():
            self.speak("Selfie capture is already in progress. Keep your face in view and smile.", force=True)
            return
        self.selfie_active = True
        try:
            speech.cancelSpeech()
        except Exception:
            pass
        self._selfie_thread = threading.Thread(
            target=self._capture_selfie_flow, name="FaceGuideSelfieCapture", daemon=True
        )
        self._selfie_thread.start()

    def _capture_selfie_flow(self):
        temporary_cap = None
        try:
            face_path = os.path.join(BASE, "faceGuide_data", "haarcascade_frontalface_default.xml")
            smile_path = os.path.join(BASE, "faceGuide_data", "haarcascade_smile.xml")
            if not os.path.exists(face_path):
                face_path = os.path.join(os.path.dirname(cv2.__file__), "data", "haarcascade_frontalface_default.xml")
            if not os.path.exists(smile_path):
                smile_path = os.path.join(os.path.dirname(cv2.__file__), "data", "haarcascade_smile.xml")
            face_detector = cv2.CascadeClassifier(face_path)
            smile_detector = cv2.CascadeClassifier(smile_path)
            alt_path = os.path.join(BASE, "faceGuide_data", "haarcascade_frontalface_alt2.xml")
            fallback_face_detector = cv2.CascadeClassifier(alt_path) if os.path.exists(alt_path) else None
            if face_detector.empty() or smile_detector.empty():
                self.speak("Selfie capture is unavailable because the face or smile detector could not be loaded.", force=True)
                return

            use_running_camera = self.running
            if not use_running_camera:
                temporary_cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
                if not temporary_cap.isOpened():
                    self.speak("Selfie failed. The camera is unavailable.", force=True)
                    return

            self.speak("Selfie mode. Face the camera. Keep your head still and smile naturally. I will count three, two, one before taking the picture.", force=True)
            started = time.monotonic()
            last_reminder = started
            stable_count = 0
            last_box = None
            countdown_phase = None
            countdown_stage_at = 0.0
            captured_frame = None
            selfie_lighting_state = None

            while time.monotonic() - started < 35.0:
                if use_running_camera:
                    with self._frame_lock:
                        frame = self._latest_frame.copy() if self._latest_frame is not None else None
                    time.sleep(0.12)
                else:
                    ok, frame = temporary_cap.read()
                    if not ok:
                        frame = None
                    time.sleep(0.08)

                if frame is None:
                    continue
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                faces = self._detect_faces_with_fallback(gray, face_detector, (fallback_face_detector,))
                if len(faces) == 0:
                    stable_count = 0
                    last_box = None
                    countdown_phase = None
                    if time.monotonic() - last_reminder >= 8.0:
                        self.speak("I cannot detect your face. Turn your face toward the camera and place a light in front of you.")
                        last_reminder = time.monotonic()
                    continue

                x, y, w, h = max(faces, key=lambda f: int(f[2]) * int(f[3]))
                box = (x, y, w, h)
                if last_box is not None:
                    dx = abs(x - last_box[0])
                    dy = abs(y - last_box[1])
                    dw = abs(w - last_box[2])
                    dh = abs(h - last_box[3])
                    if dx <= max(14, w * 0.06) and dy <= max(14, h * 0.06) and dw <= max(12, w * 0.07) and dh <= max(12, h * 0.07):
                        stable_count += 1
                    else:
                        stable_count = 0
                        countdown_phase = None
                last_box = box

                roi = gray[y:y+h, x:x+w]
                face_brightness = float(roi.mean()) if roi.size else 0.0
                if face_brightness < self.DARK_THRESHOLD:
                    if selfie_lighting_state != "dark" and time.monotonic() - last_reminder >= 1.0:
                        self.speak("Lighting is too low on your face. Add light in front of you.")
                        last_reminder = time.monotonic()
                    selfie_lighting_state = "dark"
                elif face_brightness >= self.LIGHT_OK_THRESHOLD and selfie_lighting_state != "good":
                    self.speak("Lighting is good.")
                    selfie_lighting_state = "good"
                # Smile cascades generally detect the mouth in the lower half of the face.
                mouth_region = roi[int(h * 0.30):, :]
                smiles = smile_detector.detectMultiScale(
                    cv2.equalizeHist(mouth_region), scaleFactor=1.1, minNeighbors=12,
                    minSize=(max(15, int(w * 0.15)), max(8, int(h * 0.06)))
                )
                smiling = len(smiles) > 0

                if stable_count < 5:
                    countdown_phase = None
                    if time.monotonic() - last_reminder >= 8.0:
                        self.speak("Hold still with your face toward the camera.")
                        last_reminder = time.monotonic()
                    continue
                if not smiling:
                    countdown_phase = None
                    if time.monotonic() - last_reminder >= 8.0:
                        self.speak("I can see your face. Give a natural smile for the countdown.")
                        last_reminder = time.monotonic()
                    continue

                now = time.monotonic()
                if countdown_phase is None:
                    self.speak("Smile detected. Hold still. Countdown begins in two seconds.", force=True)
                    countdown_phase = "intro"
                    countdown_stage_at = now
                    continue
                if countdown_phase == "intro" and now - countdown_stage_at >= 2.5:
                    self.speak("Three", force=True)
                    countdown_phase = "three"
                    countdown_stage_at = now
                    continue
                if countdown_phase == "three" and now - countdown_stage_at >= 1.2:
                    self.speak("Two", force=True)
                    countdown_phase = "two"
                    countdown_stage_at = now
                    continue
                if countdown_phase == "two" and now - countdown_stage_at >= 1.2:
                    self.speak("One", force=True)
                    countdown_phase = "one"
                    countdown_stage_at = now
                    continue
                if countdown_phase == "one" and now - countdown_stage_at >= 1.3:
                    # Capture only if face stability and smile were confirmed this frame.
                    captured_frame = frame.copy()
                    break

            if captured_frame is None:
                self.speak("Selfie not captured. I could not confirm a steady face and detectable smile within 35 seconds. Try better lighting and a natural smile.", force=True)
                return

            configured_folder = self.settings.get("selfie_folder", "").strip()
            pictures = os.path.expandvars(os.path.expanduser(configured_folder)) if configured_folder else os.path.join(
                os.path.expanduser("~"), "Pictures", "FaceGuide Selfies"
            )
            pictures = os.path.abspath(pictures)
            os.makedirs(pictures, exist_ok=True)
            configured_prefix = self.settings.get("selfie_prefix", "FaceGuide_Selfie").strip()
            safe_prefix = "".join(
                character for character in configured_prefix
                if character.isalnum() or character in ("-", "_")
            ).strip("-_") or "FaceGuide_Selfie"
            stamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
            path = os.path.join(pictures, safe_prefix + "_" + stamp + ".jpg")
            if not cv2.imwrite(path, captured_frame):
                self.speak("Selfie could not be saved. Please check the Pictures folder permissions.", force=True)
                return
            self.speak("Selfie captured and saved. Folder: " + pictures + ". Filename: " + os.path.basename(path), force=True)
        except Exception:
            self.speak("Selfie capture failed. Check that the camera is available and try again.", force=True)
        finally:
            self.selfie_active = False
            if temporary_cap is not None:
                try:
                    temporary_cap.release()
                except Exception:
                    pass

    def script_status(self, gesture):
        camera = "running" if self.running else "stopped"
        face = "detected" if self._camera_face_detected else "not currently detected"
        lighting = self._camera_lighting_state
        distance = self._camera_distance_state
        selfie = "active" if self.selfie_active else "inactive"
        try:
            ui.message(
                "FaceGuide Modern status. Camera " + camera + ". Face " + face +
                ". Lighting " + lighting + ". Distance " + distance +
                ". Selfie mode " + selfie + ". OpenCV " + cv2.__version__ + " is loaded."
            )
        except Exception:
            ui.message("FaceGuide Modern status unavailable.")

    __gestures = {
        "kb:NVDA+alt+g": "toggle",
        "kb:NVDA+alt+shift+g": "status",
        "kb:NVDA+alt+shift+s": "settings",
        "kb:NVDA+alt+shift+t": "tutorial",
        "kb:NVDA+alt+shift+f": "community",
        "kb:NVDA+alt+shift+c": "capture_selfie",
        "kb:NVDA+alt+shift+p": "capture_selfie",
    }
