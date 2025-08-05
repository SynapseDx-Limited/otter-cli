# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is an unofficial Python API client library for Otter.ai, a speech-to-text transcription service. The library provides programmatic access to Otter.ai's functionality including speech uploads, downloads, speaker management, and more.

## Development Commands

### Installation
```bash
# Install in development mode
pip install -e .

# Or in a virtual environment (recommended)
python3 -m venv env
source env/bin/activate
pip install -e .
```

### Testing
No test framework is currently set up. When implementing tests, check for common Python testing frameworks like pytest or unittest.

### Linting
No linting configuration found. Consider using tools like:
- `ruff` or `flake8` for Python linting
- `black` for code formatting
- `mypy` for type checking

## Architecture

### Core Components

1. **OtterAI Class** (`otterai/otterai.py`): Main API client class
   - Handles authentication and session management
   - Implements all API endpoints as methods
   - Manages cookies and user ID state

2. **OtterAIException**: Custom exception class for API errors

### Key Implementation Details

- **Base URLs**: 
  - API: `https://otter.ai/forward/api/v1/`
  - S3: `https://s3.us-west-2.amazonaws.com/`

- **Authentication**: Uses basic auth for login, then maintains session with cookies and userid

- **Response Handling**: All methods return a consistent response format:
  ```python
  {'status': http_status_code, 'data': response_data}
  ```

- **File Operations**:
  - Upload: Uses multipart encoding to S3 with pre-signed URLs
  - Download: Supports multiple formats (txt, pdf, mp3, docx, srt) as zip

### API Methods Structure

Each API method follows a similar pattern:
1. Build API URL
2. Check userid validity (for authenticated endpoints)
3. Prepare query parameters/payload
4. Make HTTP request
5. Return standardized response

### Dependencies

- `requests`: HTTP client
- `requests_toolbelt`: For multipart file uploads
- `xml.etree.ElementTree`: For parsing S3 upload responses
- `click`: CLI framework
- `keyring`: Secure credential storage
- `tabulate`: Table formatting
- `tqdm`: Progress bars

## CLI Usage

The project now includes a command-line interface (`otter`) for easy interaction with Otter.ai:

### Authentication
```bash
# Login (credentials stored securely in keyring)
otter auth login

# Check authentication status
otter auth status

# Logout
otter auth logout
```

### List and Search Speeches
```bash
# List all speeches
otter list all

# List with options
otter list all --page-size 50 --format json --output speeches.json

# Get specific speech details
otter list get <speech_id>

# Search within a speech
otter list search "action items" --speech-id <id>
```

### Download Transcripts
```bash
# Download single speech
otter download one <speech_id> --format txt

# Download all speeches
otter download all --format txt --output-dir ./transcripts

# Download with multiple formats
otter download one <speech_id> --format all  # Downloads as zip with all formats
```

### Configuration
- Credentials stored in: `~/.otter/config.json` (encrypted via keyring)
- Default download directory: `~/Downloads/otter/`
- Environment variable support: `OTTER_PASSWORD`

## CLI Architecture

### Package Structure
```
otter_cli/
├── cli.py              # Main entry point
├── config.py           # Configuration management
├── formatter.py        # Output formatting (table, JSON, CSV)
├── commands/
│   ├── auth.py         # Authentication commands
│   ├── speeches.py     # List/search commands
│   └── download.py     # Download commands
```

### Key Design Decisions
- Uses `click` for command parsing
- Secure credential storage with `keyring`
- Progress bars for bulk operations
- Multiple output formats for programmatic access
- Respects rate limits to avoid account suspension

## TODO Items in Code

- `speech_start()` method: Implement WebSocket connection for live transcription
- `stop_speech()` method: Complete implementation
- Speaker assignment to speech transcripts functionality
- Meeting intelligence extraction features in CLI

## Remote Repositories

- Github User: MPIsaac-Per, Remote: https://github.com/MPIsaac-Per/otter-cli
  - Use github-per tools for this repository