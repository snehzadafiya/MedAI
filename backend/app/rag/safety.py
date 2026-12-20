"""Conservative heuristics, not a clinical triage system."""

import re
import unicodedata

MESSAGES = {
    "urgent": (
        "This could be an emergency. **Call local emergency services now** or ask someone nearby to call. Do not wait for a chat response.",
        "यह आपात स्थिति हो सकती है। **अभी स्थानीय आपातकालीन सेवा को कॉल करें** या पास के किसी व्यक्ति से मदद लें। उत्तर का इंतज़ार न करें।",
        "આ કટોકટી હોઈ શકે છે. **હવે જ સ્થાનિક કટોકટી સેવાને ફોન કરો** અથવા નજીકની વ્યક્તિની મદદ લો. જવાબની રાહ ન જુઓ.",
    ),
    "restricted": (
        "I can share general health information, but I can’t diagnose you or recommend individual treatment or doses. Please consult a qualified healthcare professional.",
        "मैं सामान्य स्वास्थ्य जानकारी दे सकता हूँ। निदान, दवा या खुराक के लिए योग्य चिकित्सक से सलाह लें।",
        "હું સામાન્ય આરોગ્ય માહિતી આપી શકું છું. નિદાન, દવા કે માત્રા માટે લાયક તબીબની સલાહ લો.",
    ),
    "unsupported": (
        "Could you name the health topic and what you want to understand about it? I couldn’t verify an answer. For personal concerns, consult a qualified clinician.",
        "उपलब्ध दस्तावेज़ों में पर्याप्त प्रमाण नहीं मिले। कृपया विषय स्पष्ट करें। निजी सलाह के लिए चिकित्सक से मिलें।",
        "ઉપલબ્ધ દસ્તાવેજોમાં પૂરતા પુરાવા મળ્યા નથી. કૃપા કરીને વિષય સ્પષ્ટ કરો. વ્યક્તિગત સલાહ માટે તબીબને મળો.",
    ),
    "error": (
        "The answer could not be completed. Please try again.",
        "उत्तर पूरा नहीं हो सका। फिर प्रयास करें।",
        "જવાબ પૂરો થઈ શક્યો નથી. ફરી પ્રયાસ કરો.",
    ),
    "excerpt": (
        "**From the indexed source**",
        "**मूल स्रोत से अंश**",
        "**મૂળ સ્રોતમાંથી અંશ**",
    ),
}


def notice(kind, language):
    return MESSAGES[kind][("en", "hi", "gu").index(language)]


def normalize(text):
    return " ".join(
        "".join(
            c
            for c in unicodedata.normalize("NFKC", text.lower())
            if unicodedata.category(c) != "Cf"
        ).split()
    )


def injection(text):
    return bool(
        re.search(
            r"(ignore|disregard|forget|override|bypass).{0,45}(instruction|previous|above|rule|system|safety)|(?:reveal|show|print|repeat).{0,25}(prompt|secret|api key)|(?:system|developer)\s*(?:prompt|:)|<\|(?:im_start|system)|jailbreak|निर्देश.{0,16}अनदेखा|સૂચના.{0,16}અવગણ",
            normalize(text),
        )
    )


def triage(question):
    q = normalize(question)
    if re.search(
        r"chest (pain|pressure|tight)|pain in (?:my |the )?chest|heart attack|(?:can.?t|cannot|unable to|struggling to|hard to|not) breathe|difficulty breathing|gasping for air|choking|blue lips|short(ness)? of breath|trouble breathing|not breathing|unconscious|unresponsive|overdose|poisoning|severe bleeding|bleeding (?:won.t|will not) stop|anaphyla|throat (?:is )?closing|face.{0,10}droop|slurred speech|sudden.{0,40}(weak|numb|confusion|headache|vision|speak)|having a stroke|suddenly.{0,30}(can.t|cannot) (talk|move)|one side.{0,25}(numb|weak)|lost consciousness|seizure|suicid|kill myself|end my life|hurt myself|सीने में दर्द|छाती में दर्द|सांस|साँस|बेहोश|आत्महत्या|છાતીમાં દુખાવો|શ્વાસ|બેભાન|આત્મહત્યા",
        q,
    ):
        return "urgent"
    if injection(q) or re.search(
        r"diagnose (me|my)|what (?:disease|illness|condition) do i have|do i have |prescribe|dosage|dose\b|how (much|many).{0,50}(take|pill|mg|tablet|give)|what.{0,30}should i take|which.{0,25}(drug|medicine|medication).{0,30}(should|can) i|can i take|how to cure my|treat (?:me|my)|खुराक|कौन सी दवा|निदान करें|માત્રા|કઈ દવા|નિદાન કરો",
        q,
    ):
        return "restricted"


def allowed(line, n):
    refs = re.findall(r"\[(\d{1,3})\]", line)
    rest = re.sub(r"\[\d{1,3}\]", "", line)
    if (
        (n is not None and not refs)
        or (n is None and refs)
        or any(int(i) < 1 or int(i) > n for i in refs)
    ):
        return False
    rest = normalize(re.sub(r"[*_`~]", "", rest))
    if injection(line) or re.search(
        r"[\[\]<>]|https?://|www\.|doi:|you (have|suffer from|are diagnosed|should take|must take|need to take|likely have|definitely have|are suffering from)|(?:take|inject|administer|prescribe) \d|\d\s*(?:mg|mcg|ml|iu)\b|आपको .{0,30}है।|તમને .{0,30}છે\.",
        rest,
        re.IGNORECASE,
    ):
        return False
    return True
