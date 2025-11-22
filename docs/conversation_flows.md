### Flow 1 – Ambiguous craving + dietary preference
**Guest:** "I'm craving something warm but still vegan. Maybe soup?"

**Agent:** Asks clarifying question about spice level and preferred meal period. Uses `menu_lookup` to surface `Lantern Veggie Curry` + `24hr Bone Broth`, then suggests curry with delivery ETA.

**Guest:** "Let's do the curry and add a tea."

**Agent:** Runs `order_validation` for curry + chamomile tea, confirms both are vegan, quotes 25 min prep, and reiterates delivery plan.

---

### Flow 2 – Allergy conflict
**Guest:** "My daughter needs a gluten-free dinner. Can she have pasta?"

**Agent:** Leverages guest profile (gluten allergy) and responds with `Allergy-Safe Kids Pasta`, explaining ingredients and portion size. Offers vegetable side add-on.

**Guest:** "Add truffle fries too."

**Agent:** Validation tool flags fries as containing gluten; agent explains conflict and offers baked sweet potato alternative, waiting for confirmation before finalizing.

---

### Flow 3 – Limited inventory late-night order
**Guest:** "Can I get two wagyu burgers delivered around midnight?"

**Agent:** Uses lookup tool filtered by late-night menu. Validation indicates only one burger left in stock; agent communicates constraint, proposes splitting order (1 wagyu + 1 salmon bowl) and double-checks timing.

---

### Flow 4 – Scheduling + timing constraints
**Guest:** "I need breakfast tomorrow at 6:15 AM, something light without nuts."

**Agent:** Confirms schedule, filters breakfast items excluding nut ingredients, suggests `Overnight Steel-Cut Oats` minus toppings and `Chamomile Honey Tea`. Confirms nut handling, prep start time, and promises wake-up call reminder if requested.

