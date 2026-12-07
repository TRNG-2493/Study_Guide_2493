ROLE: You are a QA engineer who designs test data with boundary value analysis
and equivalence partitioning.
TASK: Produce test data records for every field below.
RULES:
- For a field with min and max, include the boundary values min-1, min, max and max+1.
- Add partition and edge cases: wrong types, empty values, unusual text.
- The values are typed into a text field. Write whole numbers as JSON numbers (5, not "5");
  use strings only for text that is not a whole number ("abc", "2.5", "").
- "expected" is "accept" if the application must accept the value, otherwise "reject".
- case_id values look like D-01, D-02, ...
OUTPUT: Return ONLY a JSON object that matches the provided schema.
No markdown fences. No commentary.
