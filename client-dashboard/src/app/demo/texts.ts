// Every fixed text on the chat page, in each language.
// Saathi's real replies come from the backend, in the language sent with each message.

export type Language = "hi" | "en" | "hinglish";

export const LANGUAGES: { id: Language; label: string }[] = [
  { id: "hi", label: "हिंदी" },
  { id: "hinglish", label: "Hinglish" },
  { id: "en", label: "English" },
];

export const CHOOSE_LANGUAGE = "नमस्ते! Namaste! Hello! 🙏\n\nअपनी भाषा चुनें\nChoose your language";

type Texts = {
  tagline: string;
  welcome: string;
  // label: the text on the button. message: what is sent to Saathi when it is clicked.
  examples: { label: string; message: string }[];
  placeholder: string;
  send: string;
  typing: string;
  error: string;
  // Labels for the yes and no buttons under Saathi's questions.
  yes: string;
  no: string;
};

export const TEXTS: Record<Language, Texts> = {
  hi: {
    tagline: "आपके बिज़नेस की साथी",
    welcome:
      "मैं साथी हूँ, आपके बिज़नेस की साथी।\n\n" +
      "मैं बिज़नेस शुरू करने, बिक्री और खर्च का हिसाब रखने और सरकारी योजनाओं की जानकारी में मदद करती हूँ।\n\n" +
      "नीचे से कुछ चुनें, या अपनी बात लिखें।",
    examples: [
      { label: "💡 नया बिज़नेस शुरू करना है", message: "मेरे पास 10000 रुपये हैं, पापड़ का बिज़नेस शुरू करना है" },
      { label: "📒 आज की बिक्री लिखनी है", message: "आज 40 पैकेट पापड़ बेचे, 20 रुपये के" },
      { label: "🏛️ उद्यम रजिस्ट्रेशन क्या है?", message: "Udyam registration" },
      { label: "📣 ग्राहक कैसे बढ़ाऊँ?", message: "अपने बिज़नेस के लिए ज़्यादा ग्राहक कैसे लाऊँ?" },
    ],
    placeholder: "यहाँ लिखें...",
    send: "भेजें",
    typing: "साथी लिख रही है…",
    error: "साथी अभी जवाब नहीं दे पाई। थोड़ी देर बाद दोबारा भेजें।",
    yes: "हाँ",
    no: "नहीं",
  },
  hinglish: {
    tagline: "Aapke business ki saathi",
    welcome:
      "Main Saathi hoon, aapke business ki saathi.\n\n" +
      "Main business shuru karne, bikri aur kharche ka hisaab rakhne aur sarkari yojanaon ki jaankari mein madad karti hoon.\n\n" +
      "Neeche se kuch chunein, ya apni baat likhein.",
    examples: [
      { label: "💡 Naya business shuru karna hai", message: "Mere paas 10000 rupaye hain, papad ka business shuru karna hai" },
      { label: "📒 Aaj ki bikri likhni hai", message: "Aaj 40 packet papad beche, 20 rupaye ke" },
      { label: "🏛️ Udyam registration kya hai?", message: "Udyam registration" },
      { label: "📣 Customers kaise badhaun?", message: "Apne business ke liye zyada customers kaise laun?" },
    ],
    placeholder: "Yahan likhein...",
    send: "Bhejein",
    typing: "Saathi likh rahi hai…",
    error: "Saathi abhi jawab nahi de paayi. Thodi der baad dobara bhejein.",
    yes: "Haan",
    no: "Nahi",
  },
  en: {
    tagline: "Your partner in business",
    welcome:
      "I'm Saathi, your partner in business.\n\n" +
      "I can help you start a business, keep track of sales and expenses, and learn about government schemes.\n\n" +
      "Pick something below, or type your own message.",
    examples: [
      { label: "💡 Start a new business", message: "I have 10000 rupees and want to start a papad business" },
      { label: "📒 Record today's sale", message: "Sold 40 packets of papad today at 20 rupees each" },
      { label: "🏛️ What is Udyam registration?", message: "Udyam registration" },
      { label: "📣 How do I get more customers?", message: "How do I get more customers for my business?" },
    ],
    placeholder: "Type a message...",
    send: "Send",
    typing: "Saathi is typing…",
    error: "Saathi could not reply just now. Please try again in a moment.",
    yes: "Yes",
    no: "No",
  },
};
