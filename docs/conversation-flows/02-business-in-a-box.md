# Flow: Business-in-a-Box

Trigger: she describes a business idea or says she wants to start something.
Goal: give a clear start plan based on her real numbers and verified local data.

## Rules
- Ask one question at a time, maximum 4 questions before the first answer.
- Use only verified local price data. If a price is unknown, say so and ask her.
- Never promise profit. Say "अनुमान" (estimate) for every figure.
- Reply short in voice. Send the full plan as a text message too.

## Questions (in order)
1. What will you make or sell?
2. Where (village/town)?
3. How much money do you have to start?
4. What skills or equipment do you already have?

## Output (a 6-part plan)
1. Start-up cost estimate (itemised)
2. Selling price suggestion
3. Break-even (how many sales to cover costs)
4. Main risks (2 or 3, plain words)
5. Licences or registrations needed (points to flow 04 for details)
6. 30-day checklist (week-by-week, 3 to 4 items per week)

## Example voice summary
"आपका अनुमानित शुरुआती खर्च X रुपये है। इतने पैकेट बिकने पर खर्च निकल आएगा।
पूरा प्लान मैंने लिख भेजा है।"

## Edge cases
- Capital too low for the idea: suggest a smaller start, do not refuse.
- Idea needs a licence (for example food): mention it and point to flow 04.
- No local price data: say "इसका भाव मेरे पास पक्का नहीं है, आप बताइए"
  and use her number, marked as hers.
- Several ideas: pick one, ask which first.

## Ends with
"कल का काम:" followed by the first item of the 30-day checklist.

## Handoff trigger
If she says she is stuck or wants to talk to a person, go to flow 05.