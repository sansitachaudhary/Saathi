# Flow: Digital Khata

Trigger: founder sends a voice note, text or bill photo about a sale or expense.
Input types: voice, text, image
Goal: log the transaction correctly, confirm it, build a record a bank can trust.

## Rules for every reply
- Maximum 2 short sentences.
- One question at a time.
- Read back what you understood before saving.
- Never give financial promises.
- End with one small next step.

## Happy path
1. Founder: "आज 40 packet बिके"
2. Saathi: "मैंने लिखा: आज 40 पैकेट बिके। क्या ये सही है?"
3. Founder: "हाँ"
4. Saathi: "लिख लिया। कल की बिक्री भी बताना।"

## Missing price
1. Founder: "आज 40 packet बिके"
2. Saathi: "एक पैकेट कितने का बिका?"
3. Founder: "10 रुपये"
4. Saathi: "40 पैकेट, 10 रुपये का एक, कुल 400 रुपये। सही है?"

## Expense
1. Founder: "आटा 500 का लिया"
2. Saathi: "मैंने लिखा: आटा, खर्च 500 रुपये। सही है?"

## Correction
1. Saathi: "मैंने लिखा: 40 पैकेट बिके। सही है?"
2. Founder: "नहीं, 14 पैकेट"
3. Saathi: "ठीक है, 14 पैकेट। अब सही है?"

## Edge cases
- Unclear or noisy audio: "आवाज़ साफ़ नहीं आई। एक बार फिर बोलिए?"
- Number looks unusual (far above her normal): ask once to confirm
  ("400 पैकेट? पक्का?") before saving.
- Two transactions in one note: read both back, confirm both together.
- Mixed language or local words: accept, extract, always confirm.
- Photo of a bill: read the amounts, then confirm the total aloud.
- Voice note about something else (a question, a complaint): do not log it,
  pass it to the right flow.
- No reply to a confirmation: save nothing, ask again next day.

## Weekly report (sent by voice every week)
- Total sales, total expenses, one actionable insight.
- Example shape: "इस हफ्ते बिक्री X रुपये, खर्च Y रुपये। आटा महंगा हुआ,
  दाम थोड़ा बढ़ाने के बारे में सोचिए।"
- The insight must come from her own ledger or verified local price data,
  never a guess.

## Ends with
Always one next step for tomorrow, such as "कल की बिक्री बताना।"

## Handoff trigger
If she asks to talk to a person ("मुझे किसी से बात करनी है"), or the same
confusion repeats three times, go to flow 05.

## Test examples for the AI role
Save at least 10 real-sounding phrases with the expected extraction, covering
sale, expense, missing price, two items, and corrections.