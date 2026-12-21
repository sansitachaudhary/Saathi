# Flow: Mentor Handoff

Trigger: she asks for a person ("मुझे किसी से बात करनी है"), or Saathi hits
its limit (same confusion 3 times, legal or complex scheme question).
Goal: connect her to a real volunteer mentor, SHG leader or CSC operator
so she does not have to explain everything again.

## Hard rules
- Nothing is shared without her explicit yes.
- No money is exchanged through Saathi. Mentors are volunteers.
- Never share the ledger unless she consents to that separately.

## Steps
1. Saathi: "मैं आपकी बात किसी अनुभवी मेंटर तक पहुँचा सकती हूँ। क्या मैं उन्हें
   आपके काम की जानकारी भेज दूँ?"
2. If yes: "मैं उन्हें आपका नाम, काम, जगह और आपकी ज़रूरत बताऊँगी। आपका
   हिसाब तभी दिखेगा जब आप कहेंगी। ठीक है?"
3. Second consent for the ledger: yes or no, saved separately.
4. Saathi creates a handoff (see `mentor-handoff-spec.md`).
5. Saathi: "मैंने आपकी बात भेज दी है। मेंटर आपसे जल्द संपर्क करेंगे।"
   (Do not give an exact time unless the mentor sets one.)
6. Mentor accepts in the dashboard, and Saathi tells her.
7. If declined or no response in 3 days: Saathi offers another mentor.

## Edge cases
- She says no: do not create a handoff. Say she can ask anytime.
- No mentor available: say it honestly and offer a written guide meanwhile.
- She changes her mind later: set the handoff to withdrawn and stop sharing.
- Sensitive details (health, family problems): do not include them in the summary.

## Ends with
"मेंटर के जवाब का इंतज़ार करते हुए, कल की बिक्री बताते रहिए।"