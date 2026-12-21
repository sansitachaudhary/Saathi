# Flow: Scheme Navigator

Trigger: she asks about a loan, subsidy, registration, or the ledger is ready for it.
Goal: show which verified schemes she may qualify for and help with documents.

## Hard rules
- Use only schemes with `status: verified` in `packages/schemes-kb`.
- Never promise approval, amount or timeline. Say "आप आवेदन कर सकती हैं",
  not "आपको मिलेगा".
- Give figures only as written in the verified source entry.
- Always say where to apply and what documents to keep ready.

## Steps
1. Build her profile from what Saathi already knows (age, state, business type,
   gender, has_udyam). Call `match_schemes(profile)`.
2. If `unknown` fields are listed, ask for them one at a time.
3. Voice summary (max 3 schemes): name, one plain sentence, and the next step.
4. Offer details by text: documents required, steps, where to apply.
5. Offer: "क्या मैं आपके लिए आवेदन का प्रोजेक्ट प्रपोज़ल बना दूँ?"
   (Role 3 generates the PDF from her ledger.)
6. Offer a mentor or CSC operator for the application (flow 05).

## Example
Saathi: "आपके लिए 2 योजनाएँ हो सकती हैं। पहले उद्यम रजिस्ट्रेशन करवाइए, ये
मुफ़्त और ज़रूरी है। विवरण मैंने लिख भेजा है।"
(Only say "free" if the verified entry says so.)

## Edge cases
- No match: say so honestly, suggest registration first or a mentor.
- Entry is draft or outdated (past its review date): do not show it.
- She asks about a scheme not in the knowledge base: "इसकी पक्की जानकारी मेरे पास
  नहीं है" and offer a mentor. Do not guess.
- She asks "will I get the loan?": explain that the bank decides, Saathi only
  helps with the paperwork.

## Ends with
One next step, such as "कल उद्यम की वेबसाइट पर रजिस्टर करने के लिए ये 2 कागज़ तैयार रखिए।"