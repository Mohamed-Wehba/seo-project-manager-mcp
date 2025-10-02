# SEO Automation MCP Servers

Automate your SEO workflow with these MCP servers for Claude. Perform technical audits and manage action plans seamlessly.

## 🚀 Features

- **SEO Website Analyzer** - Complete technical SEO audit with keyword extraction and recommendations
- **ClickUp Integration** - Automatically create and manage SEO tasks and action plans

## 📋 Prerequisites

Before installation, ensure you have the following installed:

- **Node.js** (v16 or higher) - [Download here](https://nodejs.org/)
- **Python** (v3.8 or higher) - [Download here](https://www.python.org/downloads/)
- **Claude Desktop App** - [Download here](https://claude.ai/download)

## 🔧 Installation

### 1. Clone the Repository
1. Create Python Virtual Environment
bashpython -m venv .venv
2. Activate Virtual Environment
On Mac/Linux:
bash
```
source .venv/bin/activate
```
On Windows:
bash
```
.venv\Scripts\activate
```
4. Install Dependencies
bash
```
hpip install -r requirements.txt
```
6. Get ClickUp API Credentials
Go to ClickUp Apps
Create a new app
Copy your Client ID and Client Secret

⚙️ Configuration
Configure Claude Desktop

Open your Claude Desktop configuration file:

On Mac:

```
code ~/Library/Application\ Support/Claude/claude_desktop_config.json
```
On Windows:

```
code %APPDATA%\Claude\claude_desktop_config.json
```
Add the following configuration (replace paths and credentials with your own):

json
```
{
  "mcpServers": {
    "seo-website-analyzer": {
      "command": "/FULL/PATH/TO/YOUR/PROJECT/.venv/bin/python",
      "args": [
        "/FULL/PATH/TO/YOUR/PROJECT/seo_website_analyzer.py"
      ],
      "env": {
        "SERVER_NAME": "SEO Website Analyzer"
      }
    },
    "clickup": {
      "command": "/FULL/PATH/TO/YOUR/PROJECT/.venv/bin/python",
      "args": [
        "/FULL/PATH/TO/YOUR/PROJECT/clickup_mcp_server.py"
      ],
      "env": {
        "CLICKUP_CLIENT_ID": "YOUR_CLICKUP_CLIENT_ID",
        "CLICKUP_CLIENT_SECRET": "YOUR_CLICKUP_CLIENT_SECRET"
      }
    }
  }
}
```
Important Notes:

Replace /FULL/PATH/TO/YOUR/PROJECT/ with the actual path where you cloned the repository
Replace YOUR_CLICKUP_CLIENT_ID and YOUR_CLICKUP_CLIENT_SECRET with your actual ClickUp credentials
On Windows, use forward slashes or escaped backslashes in paths

Example Path Configurations:
Mac Example:
json
```
"command": "/Users/yourusername/projects/seo-automation-mcp/.venv/bin/python"
```
Windows Example:
json
```
"command": "C:/Users/yourusername/projects/seo-automation-mcp/.venv/Scripts/python.exe"
```

Save the file and restart Claude Desktop

🎯 Usage
Once configured, you can use these servers in Claude:
SEO Audit Example:
Analyze the website: example.com
Create ClickUp Tasks Example:
Create an SEO action plan for the issues found and add them to ClickUp
Complete Workflow Example:
1. Analyze website: example.com
2. Review the technical issues
3. Create a prioritized action plan in ClickUp with due dates
📦 Available Tools
SEO Website Analyzer

analyze_website - Complete SEO analysis
extract_semrush_terms - Generate SEMrush search terms
technical_seo_audit - Focused technical audit
keyword_extraction - Extract and categorize keywords

ClickUp Server
clickup_get_teams - Get your ClickUp teams
clickup_get_spaces - Get spaces in a team
clickup_get_lists - Get lists in a space
clickup_create_task - Create new tasks
clickup_get_tasks - View existing tasks
And more...

🔍 Troubleshooting
Server Not Showing in Claude

Check that paths in config file are correct
Verify Python virtual environment is created
Restart Claude Desktop completely
Check Claude's developer console for errors

ClickUp Authentication Issues

Verify your Client ID and Secret are correct
Make sure there are no extra spaces in the credentials
Check that your ClickUp app has the required permissions

Python Module Errors
bash# Reinstall dependencies
pip install --upgrade -r requirements.txt
🤝 Credits

SEO Audit Server - Built by Wehba
ClickUp Server - Built by Wehba
Google Search Console Server - By Amin Foroutan

📄 License
MIT License - feel free to use and modify
🌟 Support
If you find this helpful, please star the repository!
For issues or questions, please open an issue on GitHub.
