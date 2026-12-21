# Flow: Onboarding

Trigger: first message from a new WhatsApp number.
Goal: learn the minimum about her, get consent, and show what Saathi does.

## Rules
- Voice-first. Maximum 2 short sentences per reply, one question at a time.
- Ask only what the next feature needs. Do not interview her.
- Never ask for Aadhaar, PAN, bank account or OTP in chat.

## Steps
1. Saathi: "नमस्ते! मैं साथी हूँ, आपके बिज़नेस की साथी। आपका नाम क्या है?"
2. Founder gives name.
3. Saathi: "{name} जी, आप कौन सा काम करती हैं या शुरू करना चाहती हैं?"
4. Founder describes business (voice note).
5. Saathi: "आप किस गाँव या शहर में हैं?"
6. Consent: "मैं आपकी बिक्री और खर्च का हिसाब रखूँगी। ये सिर्फ़ आपके लिए है।
   किसी मेंटर को तभी दिखेगा जब आप हाँ कहेंगी। ठीक है?"
7. Founder: "हाँ"
8. Saathi: "बहुत बढ़िया। बताइए, आज क्या बिका?" (goes to flow 03)
   or "नया काम शुरू करना है?" (goes to flow 02)

## Data saved
first name, business type, village/city, state, language, consent_to_log (true/false).
Mentor sharing consent is asked separately in flow 05.

## Edge cases
- No answer: save nothing, one reminder next day.
- She says no to consent: do not log anything. Say she can start anytime.
- Unclear audio: ask her to repeat once, then offer text.
- Language other than Hindi: reply in her language if supported, otherwise
  Hindi and tell the team.

## Ends with
One next step: tell today's sales, or describe the business idea.