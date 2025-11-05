# Pharmacy Fraud Detection System

A web-based system that verifies pharmacy legitimacy by analyzing their online presence, validating addresses, and providing visual verification through Google Street View.

## Features

- Pharmacy website analysis and verification
- Address validation and matching
- Google Maps and Street View integration
- Risk scoring and legitimacy assessment
- Contact information verification
- PBM (Pharmacy Benefit Manager) validation
- Interactive web interface

## Prerequisites

- Python 3.x
- Google Cloud Platform API key with the following APIs enabled:
  - Google Maps Embed API
  - Street View API
  - Geocoding API

## Setup

1. Clone the repository:
```bash
git clone https://github.com/srikanthtn/EE-project.git
cd EE-project/src
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Create a `.env` file in the `src` directory with your API keys:
```
GCP_API_KEY=your_google_cloud_api_key_here
```

## Running the Application

1. Start the FastAPI server:
```bash
cd src
uvicorn api:app --reload --host 0.0.0.0 --port 8000
```

2. Open the application in your browser:
   - http://localhost:8000/templates/streetview.html

## Usage

1. Enter pharmacy details:
   - Pharmacy name (required)
   - PBM name (optional)
   - Pharmacy address (optional, helps with verification)

2. Click "Verify Pharmacy" to:
   - Search for the pharmacy's official website
   - Extract and validate contact information
   - Match provided address with website information
   - Show Google Street View and Maps for visual verification
   - Generate risk assessment and legitimacy score

## Project Structure

```
src/
├── api.py              # FastAPI application
├── config.py           # Configuration and environment variables
├── main.py            # Core analysis logic
├── requirements.txt    # Python dependencies
├── services/          # Service modules
│   ├── geocoding.py   # Google Maps/Street View integration
│   └── scraping.py    # Web scraping functions
├── utils/             # Utility functions
│   ├── text_utils.py  # Text processing
│   └── web_utils.py   # Web requests
└── templates/         # HTML templates
    └── streetview.html # Main UI
```

## API Endpoints

- `POST /api/analyze`: Main analysis endpoint
  - Request body:
    ```json
    {
      "pharmacy_name": "string",
      "pbm_name": "string",
      "address": "string"
    }
    ```
  - Returns detailed analysis including:
    - Website verification
    - Address validation
    - Geocoding results
    - Street View data
    - Risk assessment

## Development

The project uses:
- FastAPI for the backend API
- Google Maps Platform APIs for location services
- Bootstrap for the frontend UI
- Python requests and BeautifulSoup for web scraping

## Contributing

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request