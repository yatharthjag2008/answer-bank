# Answer bank

Save the answers you write for applications, then reuse them. Paste a new
question and the app shows the three saved questions closest in meaning, with
their scores and full answers.

**Live demo:** https://answer-bank-2elfolfkning5db9w2h3hz.streamlit.app/
(log in with Google to keep your own copy of the answers). The site's owner can
read what you save there. To keep your answers private, run it on your computer.

## How to run it

On Windows, with Python 3.13, from the project folder:

```
py -3.13 -m venv venv
venv\Scripts\python -m pip install -r requirements.txt
venv\Scripts\python -m streamlit run app.py --server.address 127.0.0.1
```

The first search downloads the matching model (`all-MiniLM-L6-v2`), so it needs
an internet connection and takes longer.

Keep `--server.address 127.0.0.1`. It lets only your own computer open the app,
and it turns on your own answers, with no login. Without it the app runs as the
website does.

## Your answers

The app starts with the made-up answers in `answers.example.json`. Saving your
first answer creates `private/answers.json`, which git ignores. From then on the
app uses only that file, so the example answers no longer show up.

An example entry:

- Question: What are your career goals?
- Answer: I want to build software that makes public services easier to use,
  starting with an internship on a small product team.

## Accounts on the website

With login set up, each person signs in with Google, can change the example
answers, add questions and delete their data. Without it the site is a demo that
saves nothing. To set it up:

1. Create a Supabase project and run `supabase_table.sql` in its SQL Editor.
2. In Google Cloud Console, create an OAuth client of type "Web application".
   Its redirect URI is the site's address followed by `/oauth2callback`.
3. In the app's settings on Streamlit Community Cloud, add these secrets:

```toml
[auth]
redirect_uri = "https://YOUR-APP.streamlit.app/oauth2callback"
cookie_secret = "a long random string"
client_id = "from Google"
client_secret = "from Google"
server_metadata_url = "https://accounts.google.com/.well-known/openid-configuration"

[supabase]
url = "the project URL"
key = "the secret key (starts with sb_secret_)"
```

Never put these in a file that git tracks.

## Results

Measured on the example answers with 40 questions: 20 to choose each cutoff and
20 to test it. The numbers below come from the 20 test questions. Details are in
`results.md`.

| Measure | Words | Meaning (used by the app) |
| --- | --- | --- |
| Cutoff | 0.2814 | 0.3750 |
| Overall right | 9 of 20 (45%) | 12 of 20 (60%) |
| Right answer first | 4 of 15 (27%) | 11 of 15 (73%) |
| Right answer in top 3 | 4 of 15 (27%) | 13 of 15 (87%) |
| "none" correctly rejected | 5 of 5 (100%) | 1 of 5 (20%) |

## Limits

- There are only 20 test questions, so the percentages are rough.
- It is poor at "none" cases. It rejected only 1 of 5 questions that had no
  saved answer. Always check that an answer fits before you use it.
- The cutoff was chosen using the example answers. It may suit your own answers
  less well.

## How it was made

The code was built with AI help. The test questions were written by AI.
