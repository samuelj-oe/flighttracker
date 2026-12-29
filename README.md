# OE! Flight Lookup

## Setup

1. Install Python 3, then create and activate a virtual environment in the project directory:

   **macOS/Linux**
   ```sh
   python3 -m venv .venv
   source .venv/bin/activate
   ```

   **Windows (PowerShell)**
   ```powershell
   py -m venv .venv
   .venv\Scripts\Activate.ps1
   ```

2. Install the project requirements into the activated virtual environment:

   ```sh
   python -m pip install -r requirements.txt
   ```

3. Get an API key from [freeflightmap.com](https://freeflightmap.com), then create a `.env` file in the project directory with:

   ```dotenv
   API_KEY=your_api_key_here
   ```

   Keep your API key private. The `.env` file is excluded from Git.

## Run

With the virtual environment activated, start the application:

```sh
python main.py
```

Then open [http://localhost](http://localhost) in your browser.
