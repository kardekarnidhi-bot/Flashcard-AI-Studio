# Procedure Report — PS 22: GenAI Flashcard Generator

**Student Name:** [Fill in]  
**Roll Number:** [Fill in]  
**Class:** [Fill in]  
**GitHub Repository:** [Paste link]

## 1. Problem Statement
Students need quick revision material. This project converts pasted study notes into concise question-answer flashcards using a Generative AI model and provides CSV export for offline revision.

## 2. Tools and Technologies
Python; Streamlit UI; Gemini API (Gemini Flash); Pandas; python-dotenv; JSON; CSV.

## 3. Procedure
1. Created a Python project and installed dependencies from `requirements.txt`.
2. Obtained an API key and stored it in a local `.env` file. `.env` is excluded from version control.
3. Designed a prompt to use only the supplied notes, generate the requested number of distinct cards, keep answers concise, and return JSON.
4. Implemented note input, generation settings, Gemini API call, JSON parsing, and error handling in Python.
5. Converted question-answer objects into a Pandas DataFrame.
6. Built the Streamlit interface to show the table and expandable card previews.
7. Added a CSV download button.
8. Tested with multiple subjects and reviewed outputs against the source notes.

## 4. Prompt Used
“You are an educational flashcard generator. Use only the supplied study notes. Generate the requested number of distinct question-answer flashcards at the selected difficulty. Avoid duplicates, keep questions clear and answers concise, do not invent information absent from the notes, and return only valid JSON with a flashcards array containing question and answer fields.”

**Prompt improvement:** Added “use only supplied notes; do not invent information” and required JSON output to improve reliability and make the result easy to parse.

## 5. Results and Testing
The app generates Q&A flashcards, displays them in a DataFrame and preview, and allows CSV download. Add screenshots from the actual running app here.

Suggested tests: Python fundamentals, Machine Learning, SQL, NLP, Deep Learning. Record actual results after running these tests.

## 6. Challenges and Solutions
- Unstructured responses: required JSON and added parsing with code-fence handling.
- API key security: local `.env` plus `.gitignore`.
- Hallucinated facts: prompt restricts cards to supplied notes; manually review output.
- API errors: UI displays error guidance for key, internet, or quota issues.

## 7. Conclusion and Future Improvement
The project demonstrates a practical LLM-based revision assistant. Future additions could include spaced repetition, topic tags, Anki export, and card-flip UI.
