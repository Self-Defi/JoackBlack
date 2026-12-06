# Quick start

**B.O.B. — Building on a Budget | Powered by Self-Defi**

1. Sign in to GitHub with access to [BOB-Voice-Agent-Template](https://github.com/Self-Defi/BOB-Voice-Agent-Template). Select **Use this template** → **Create a new repository**. Choose the new owner, name and visibility, then clone your new repository. See [GitHub's instructions](https://docs.github.com/en/repositories/creating-and-managing-repositories/creating-a-repository-from-a-template). Reuse is subject to [licensing](LICENSE.md).
2. With Python 3.12 or later installed, run these commands from the checkout. There are no application packages to install.

   ```sh
   python3 -m venv .venv
   .venv/bin/python -m unittest discover -s tests -v
   .venv/bin/python tests/scan.py
   .venv/bin/python app.py --demo
   ```

3. Open `http://127.0.0.1:8080` in a browser on the same computer. Paste the temporary operator key from the terminal into **Operator access**. Windows uses `py -3` to create the venv and `.venv\Scripts\python.exe` for subsequent commands.
4. Open the public simulator. Ask “What are your hours?” Then submit “I need a person” with a fictional name and a 555 callback number. Unlock the dashboard and resolve the intake. The business profile controls the mock greeting, FAQs and escalation instructions.

Use a new file with `--db path/to/new.sqlite3` to start a fresh demo. Seeding occurs only when a database has no state.
