# FerretJS 🔍

> **Enhanced JavaScript Source Map Enumeration Tool for Security Testing**

FerretJS is a powerful security testing tool designed to discover and analyze JavaScript files, extract source maps, and hunt for sensitive information and vulnerabilities in web applications. It combines automated discovery with intelligent analysis to help security researchers and penetration testers identify potential security issues.

## 🚀 Features

### 🕵️ **Discovery & Collection**
- **JavaScript Bundle Discovery**: Automatically finds and downloads JS files from target websites
- **Wayback Machine Integration**: Fetches historical JS files using `waybackurls` tool
- **VirusTotal Integration**: Leverages VirusTotal API for additional JS file discovery
- **Source Map Extraction**: Automatically downloads and processes `.js.map` files
- **Auto-Wayback Fallback**: Automatically enables wayback mode when no current JS files are found

### 🔒 **Security Analysis**
- **Secret Detection**: Advanced pattern matching for API keys, passwords, tokens, and credentials
- **Vulnerability Scanning**: Integration with retire.js for known vulnerability detection
- **Comment Analysis**: Optional analysis of JavaScript comments for sensitive information
- **Multi-threaded Analysis**: Parallel processing for faster scanning

### 🛡️ **Bypass & Evasion**
- **Cloudflare Bypass**: Multiple bypass techniques including cloudscraper
- **FlareSolverr Support**: Integration with FlareSolverr for advanced protection bypass
- **Random User-Agents**: Randomized headers to avoid detection
- **Proxy Support**: HTTP/HTTPS proxy support for testing through tools like Burp Suite

### 📊 **Reporting & Visualization**
- **Rich CLI Dashboard**: Interactive terminal interface with real-time progress
- **HTML Reports**: Comprehensive HTML reports with interactive charts
- **Multiple Export Formats**: JSON, CSV, SARIF for CI/CD integration
- **Interactive Mode**: Preview and filter results interactively

### 🐛 **Debug & Troubleshooting**
- **Timestamped Debug Logs**: Detailed logging with domain-specific filenames
- **Verbose Mode**: Extended debugging information for troubleshooting
- **Progress Tracking**: Real-time progress bars and status updates

## 📦 Installation

### Prerequisites
```bash
# Python 3.7+ required
pip install requests beautifulsoup4 colorama tqdm rich

# Optional dependencies for enhanced features
pip install cloudscraper requests-html selenium

# External tools (install via Go)
go install github.com/tomnomnom/waybackurls@latest
```

### Clone Repository
```bash
git clone https://github.com/maxmuxammil/ferret-js
cd ferretjs
```

## 🛠️ Usage

### Basic Usage
```bash
# Basic scan
python3 ferretjs.py -u https://example.com

# Scan with secret enumeration
python3 ferretjs.py -u https://example.com -e

# Generate HTML report
python3 ferretjs.py -u https://example.com -e -oH report.html
```

### Advanced Usage
```bash
# Full security scan with vulnerability detection
python3 ferretjs.py -u https://example.com -e --vuln-scan --charts

# Wayback Machine + VirusTotal scan
python3 ferretjs.py -u https://example.com --wayback-js --vt-api-key YOUR_KEY -e

# Bypass Cloudflare protection
python3 ferretjs.py -u https://example.com -cs --random-agent -e

# Use with proxy (Burp Suite)
python3 ferretjs.py -u https://example.com --proxy http://127.0.0.1:8080 --no-verify-ssl -e

# FlareSolverr for advanced protection bypass
python3 ferretjs.py -u https://example.com -fs --flare-url http://127.0.0.1:8191 -e

# Debug mode with detailed logging
python3 ferretjs.py -u https://example.com -e --debug
```

## 📚 Command Line Options

### Core Options
| Option | Description |
|--------|-------------|
| `-u, --url` | Target site URL (required) |
| `-e, --enumerate` | Enable secret/vulnerability enumeration |
| `-s, --src` | Filter source folder (e.g., src/components) |
| `-t, --threads` | Number of download threads (default: 10) |

### Discovery Options
| Option | Description |
|--------|-------------|
| `--wayback-js` | Fetch JS files from Wayback Machine |
| `--vt-api-key` | VirusTotal API key for additional discovery |
| `--save-vt-api` | Save VirusTotal API key to config |

### Analysis Options
| Option | Description |
|--------|-------------|
| `-A, --analyze-comments` | Search for secrets in JavaScript comments |
| `--vuln-scan` | Enable vulnerability scanning with retire.js |
| `--vuln-threads` | Threads for vulnerability scanning (default: 20) |

### Bypass Options
| Option | Description |
|--------|-------------|
| `-cs, --cloudscraper` | Use cloudscraper for protection bypass |
| `-fs, --flaresolverr` | Use FlareSolverr for Cloudflare bypass |
| `--flare-url` | FlareSolverr URL (default: http://127.0.0.1:8191) |
| `--random-agent` | Use random User-Agent strings |
| `--proxy` | HTTP/HTTPS proxy URL |
| `--no-verify-ssl` | Disable SSL verification |

### Output Options
| Option | Description |
|--------|-------------|
| `-oH, --output-html` | Generate HTML report |
| `--charts` | Enable interactive charts in HTML |
| `--interactive` | Enable interactive result filtering |
| `--export-format` | Export format: sarif, csv, json |
| `--export-file` | Custom export filename |

### Debug Options
| Option | Description |
|--------|-------------|
| `--debug` | Enable verbose debug logging |

## 🎯 Detection Patterns

FerretJS searches for various types of sensitive information:

### 🔑 **Credentials & Secrets**
- API Keys (AWS, Google, GitHub, etc.)
- Access Tokens & Bearer Tokens
- Database Connection Strings
- Passwords & Secret Keys
- JWT Tokens
- OAuth Secrets

### 🌐 **Infrastructure**
- IP Addresses & Internal IPs
- Email Addresses
- URLs & Endpoints
- Database Names
- Server Paths

### 🛡️ **Security Issues**
- CSRF Token Issues
- XSS Vulnerabilities (via retire.js)
- Known Vulnerable Libraries
- Hardcoded Credentials
- Exposed Configuration

## 📁 Output Structure

```
website_name/
├── bundles/              # Downloaded JS bundles
├── wayback-js/          # Historical JS files from Wayback Machine
├── output/              # Extracted source files from source maps
├── findings.txt         # Text report of discovered secrets
├── report.html          # Interactive HTML report (if requested)
└── ferretjs_export.*    # Exported results (JSON/CSV/SARIF)
```

## 🔧 Debug Logging

FerretJS creates timestamped debug logs for troubleshooting:

```
ferretjs_debug_example_com_20240804_143022.log
```

Each log file contains:
- Detailed HTTP request/response information
- Pattern matching results
- Error messages and stack traces
- Performance metrics

## 🤝 Integration

### CI/CD Pipeline
```yaml
# Example GitHub Actions workflow
- name: Run FerretJS Security Scan
  run: |
    python3 ferretjs.py -u ${{ env.TARGET_URL }} -e --export-format sarif --export-file results.sarif
    
- name: Upload SARIF results
  uses: github/codeql-action/upload-sarif@v2
  with:
    sarif_file: results.sarif
```

### Burp Suite Integration
```bash
# Configure Burp proxy
python3 ferretjs.py -e -u https://example.com --proxy http://127.0.0.1:8080 --no-verify-ssl
```

## ⚠️ Security Considerations

### Responsible Disclosure
- Only test applications you own or have explicit permission to test
- Follow responsible disclosure practices for any vulnerabilities found
- Respect rate limits and avoid aggressive scanning

### Privacy & Legal
- Be aware of privacy laws in your jurisdiction
- Obtain proper authorization before testing
- Handle discovered sensitive data responsibly

## 🐛 Troubleshooting

### Common Issues

**No JS files found:**
- Enable `--wayback-js` for historical analysis
- Check if the site uses dynamic loading
- Try bypass options (`-cs`, `-fs`)

**Rate limiting:**
- Reduce thread count with `-t`
- Use `--random-agent` for variation
- Add delays between requests

**SSL/TLS errors:**
- Use `--no-verify-ssl` (with caution)
- Check proxy configuration
- Verify target URL accessibility

**FlareSolverr issues:**
```bash
# Start FlareSolverr
docker run -d --name flaresolverr -p 8191:8191 ghcr.io/flaresolverr/flaresolverr:latest

# Test connection
python3 ferretjs.py -u https://example.com -fs --debug
```

## 📝 Examples

### Basic Security Assessment
```bash
# Quick security scan
python3 ferretjs.py -u https://target.com -e -oH security_report.html
```

### Comprehensive Analysis
```bash
# Full analysis with all features
python3 ferretjs.py -u https://target.com \
  --wayback-js \
  --vt-api-key YOUR_VT_KEY \
  -e -A \
  --vuln-scan \
  --charts \
  -oH comprehensive_report.html \
  --export-format json \
  --debug
```

### Stealth Mode
```bash
# Low-profile scanning
python3 ferretjs.py -u https://target.com \
  --random-agent \
  -t 3 \
  --proxy http://127.0.0.1:8080 \
  --no-verify-ssl \
  -e
```

## 🏆 Contributing

Contributions are welcome! Please feel free to submit issues, feature requests, or pull requests.

## 🙏 Acknowledgments

- **Max Muxammil** - Original creator and maintainer
- **waybackurls** - Historical URL discovery
- **retire.js** - JavaScript vulnerability detection
- **Rich** - Enhanced CLI interface
- **Community** - Bug reports and feature suggestions

## Screenshot

![FerretJS](images/screenshot.png)

![FerretJS - Report_Template](images/report_sample.png)

## 📄 License

This tool is for educational and authorized security testing purposes only. Users are responsible for complying with applicable laws and regulations.

---

**⚡ Happy Hunting! ⚡**

*Remember: With great power comes great responsibility. Use this tool ethically and legally.*
