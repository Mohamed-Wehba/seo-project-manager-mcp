#!/usr/bin/env python3
"""
ClickUp MCP Server - Complete Version with Subtasks
نسخة شاملة مع إدارة المهام الفرعية
"""

import asyncio
import json
import logging
import sys
from typing import Any, Dict, List, Optional, Union
from urllib.parse import urlencode
import aiohttp
from datetime import datetime, timedelta

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("clickup-mcp")

try:
    from mcp.server.models import InitializationOptions
    from mcp.server import NotificationOptions, Server
    from mcp.types import TextContent
    
    # Try to import Tool from different locations
    try:
        from mcp.types import Tool
    except ImportError:
        try:
            from mcp.server.models import Tool
        except ImportError:
            # Create a simple Tool class
            class Tool:
                def __init__(self, name: str, description: str, inputSchema: dict):
                    self.name = name
                    self.description = description
                    self.inputSchema = inputSchema
                    
                def model_dump(self):
                    return {
                        "name": self.name,
                        "description": self.description,
                        "inputSchema": self.inputSchema
                    }

except ImportError as e:
    print(f"❌ MCP import error: {e}", file=sys.stderr)
    print("Please install MCP: pip install mcp", file=sys.stderr)
    sys.exit(1)

class ClickUpAPI:
    """ClickUp API client with comprehensive endpoints including subtasks"""
    
    def __init__(self):
        self.base_url = "https://api.clickup.com/api/v2"
        self.client_id = "AAE8IB68XOS2Z90DKE9BYZ2O07IN1RUJ"
        self.client_secret = "LWI131YZ0UZ4LPJD4KH1AONEN40ZB8X8DC2YY54QNIK8P5TC87F0XO4KFJP1TBOO"
        self.access_token = None
        self.session = None
    
    async def init_session(self):
        """Initialize HTTP session"""
        if not self.session:
            self.session = aiohttp.ClientSession()
    
    async def close_session(self):
        """Close HTTP session"""
        if self.session:
            await self.session.close()
    
    def get_auth_url(self, redirect_uri: str = "http://localhost:8080/callback") -> str:
        """Generate OAuth authorization URL"""
        params = {
            "client_id": self.client_id,
            "redirect_uri": redirect_uri,
            "response_type": "code"
        }
        return f"https://app.clickup.com/api?" + urlencode(params)
    
    async def exchange_code(self, code: str, redirect_uri: str = "http://localhost:8080/callback") -> Dict[str, Any]:
        """Exchange authorization code for access token"""
        await self.init_session()
        
        data = {
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "code": code,
            "redirect_uri": redirect_uri
        }
        
        async with self.session.post(f"{self.base_url}/oauth/token", data=data) as response:
            result = await response.json()
            if "access_token" in result:
                self.access_token = result["access_token"]
                logger.info("Successfully authenticated with ClickUp")
            return result
    
    def set_access_token(self, token: str):
        """Set access token manually"""
        self.access_token = token
        logger.info("Access token set manually")
    
    async def make_request(self, method: str, endpoint: str, **kwargs) -> Dict[str, Any]:
        """Make authenticated request to ClickUp API"""
        if not self.access_token:
            raise ValueError("No access token available. Please authenticate first.")
        
        await self.init_session()
        headers = {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json"
        }
        
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        
        async with self.session.request(method, url, headers=headers, **kwargs) as response:
            if response.status == 401:
                raise ValueError("Authentication failed. Token may be expired.")
            
            try:
                return await response.json()
            except:
                return {"status": response.status, "text": await response.text()}
    
    # Basic API methods
    async def get_authorized_user(self) -> Dict[str, Any]:
        """Get information about the authenticated user"""
        return await self.make_request("GET", "/user")
    
    async def get_teams(self) -> Dict[str, Any]:
        """Get authorized teams"""
        return await self.make_request("GET", "/team")
    
    async def get_spaces(self, team_id: str) -> Dict[str, Any]:
        """Get spaces for a team"""
        return await self.make_request("GET", f"/team/{team_id}/space")
    
    async def get_folderless_lists(self, space_id: str) -> Dict[str, Any]:
        """Get lists without folders in a space"""
        return await self.make_request("GET", f"/space/{space_id}/list")
    
    async def get_tasks(self, list_id: str, **filters) -> Dict[str, Any]:
        """Get tasks from a list with optional filters"""
        params = {}
        if "include_closed" in filters:
            params["include_closed"] = str(filters["include_closed"]).lower()
        if "include_subtasks" in filters:
            params["include_subtasks"] = str(filters["include_subtasks"]).lower()
        return await self.make_request("GET", f"/list/{list_id}/task", params=params)
    
    async def get_task(self, task_id: str) -> Dict[str, Any]:
        """Get a specific task"""
        return await self.make_request("GET", f"/task/{task_id}")
    
    async def create_task(self, list_id: str, task_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new task"""
        return await self.make_request("POST", f"/list/{list_id}/task", json=task_data)
    
    async def update_task(self, task_id: str, task_data: Dict[str, Any]) -> Dict[str, Any]:
        """Update an existing task"""
        return await self.make_request("PUT", f"/task/{task_id}", json=task_data)
    
    # ========== Subtasks Methods ==========
    
    async def get_task_with_subtasks(self, task_id: str) -> Dict[str, Any]:
        """Get a task with all its subtasks"""
        params = {"include_subtasks": "true"}
        return await self.make_request("GET", f"/task/{task_id}", params=params)
    
    async def create_subtask(self, parent_task_id: str, subtask_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a subtask under a parent task"""
        # Get parent task to find the list_id
        parent_task = await self.get_task(parent_task_id)
        list_id = parent_task.get("list", {}).get("id")
        
        if not list_id:
            raise ValueError("Could not find list_id for parent task")
        
        # Add parent reference to subtask data
        subtask_data["parent"] = parent_task_id
        
        return await self.make_request("POST", f"/list/{list_id}/task", json=subtask_data)
    
    async def update_subtask(self, subtask_id: str, subtask_data: Dict[str, Any]) -> Dict[str, Any]:
        """Update a subtask"""
        return await self.make_request("PUT", f"/task/{subtask_id}", json=subtask_data)
    
    async def delete_subtask(self, subtask_id: str) -> Dict[str, Any]:
        """Delete a subtask"""
        return await self.make_request("DELETE", f"/task/{subtask_id}")
    
    async def move_subtask_to_different_parent(self, subtask_id: str, new_parent_id: str) -> Dict[str, Any]:
        """Move a subtask to a different parent task"""
        data = {"parent": new_parent_id}
        return await self.make_request("PUT", f"/task/{subtask_id}", json=data)
    
    async def convert_task_to_subtask(self, task_id: str, parent_task_id: str) -> Dict[str, Any]:
        """Convert a regular task to a subtask"""
        data = {"parent": parent_task_id}
        return await self.make_request("PUT", f"/task/{task_id}", json=data)
    
    async def convert_subtask_to_task(self, subtask_id: str) -> Dict[str, Any]:
        """Convert a subtask to a regular task (remove parent)"""
        data = {"parent": None}
        return await self.make_request("PUT", f"/task/{subtask_id}", json=data)
    
    async def get_subtasks_only(self, parent_task_id: str) -> List[Dict[str, Any]]:
        """Get only the subtasks of a parent task"""
        task_with_subtasks = await self.get_task_with_subtasks(parent_task_id)
        return task_with_subtasks.get("subtasks", [])
    
    async def analyze_subtasks_completion(self, parent_task_id: str) -> Dict[str, Any]:
        """Analyze subtasks completion for a parent task"""
        try:
            subtasks = await self.get_subtasks_only(parent_task_id)
            
            if not subtasks:
                return {
                    "parent_task_id": parent_task_id,
                    "total_subtasks": 0,
                    "message": "No subtasks found"
                }
            
            total_subtasks = len(subtasks)
            completed_subtasks = 0
            in_progress_subtasks = 0
            overdue_subtasks = 0
            
            current_timestamp = int(datetime.now().timestamp() * 1000)
            
            for subtask in subtasks:
                status = subtask.get("status", {}).get("status", "").lower()
                
                if status in ["complete", "closed", "done"]:
                    completed_subtasks += 1
                elif status in ["in progress", "active", "working"]:
                    in_progress_subtasks += 1
                
                # Check if overdue
                due_date = subtask.get("due_date")
                if due_date and int(due_date) < current_timestamp and status not in ["complete", "closed", "done"]:
                    overdue_subtasks += 1
            
            completion_rate = (completed_subtasks / total_subtasks * 100) if total_subtasks > 0 else 0
            
            return {
                "parent_task_id": parent_task_id,
                "total_subtasks": total_subtasks,
                "completed_subtasks": completed_subtasks,
                "in_progress_subtasks": in_progress_subtasks,
                "overdue_subtasks": overdue_subtasks,
                "completion_rate": round(completion_rate, 1),
                "status": "completed" if completion_rate == 100 else "in_progress" if completion_rate > 0 else "not_started"
            }
            
        except Exception as e:
            return {"error": f"Failed to analyze subtasks: {str(e)}"}

# Initialize ClickUp API
clickup = ClickUpAPI()

# Initialize MCP Server
server = Server("clickup-mcp")

@server.list_tools()
async def handle_list_tools():
    """List all available ClickUp tools"""
    tools = [
        # Authentication Tools
        {
            "name": "clickup_get_auth_url",
            "description": "Get ClickUp OAuth authorization URL",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "redirect_uri": {
                        "type": "string",
                        "description": "Redirect URI (default: http://localhost:8080/callback)",
                        "default": "http://localhost:8080/callback"
                    }
                }
            }
        },
        {
            "name": "clickup_exchange_code",
            "description": "Exchange authorization code for access token",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "code": {"type": "string", "description": "Authorization code from ClickUp"},
                    "redirect_uri": {
                        "type": "string", 
                        "description": "Redirect URI used in authorization",
                        "default": "http://localhost:8080/callback"
                    }
                },
                "required": ["code"]
            }
        },
        {
            "name": "clickup_set_token",
            "description": "Set ClickUp access token manually",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "token": {"type": "string", "description": "ClickUp access token"}
                },
                "required": ["token"]
            }
        },
        
        # Basic Tools
        {
            "name": "clickup_get_user",
            "description": "Get authenticated user information",
            "inputSchema": {"type": "object", "properties": {}}
        },
        {
            "name": "clickup_get_teams",
            "description": "Get authorized teams",
            "inputSchema": {"type": "object", "properties": {}}
        },
        {
            "name": "clickup_get_spaces",
            "description": "Get spaces for a team",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "team_id": {"type": "string", "description": "Team ID"}
                },
                "required": ["team_id"]
            }
        },
        {
            "name": "clickup_get_lists",
            "description": "Get lists in a space",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "space_id": {"type": "string", "description": "Space ID"}
                },
                "required": ["space_id"]
            }
        },
        
        # Tasks Tools
        {
            "name": "clickup_get_tasks",
            "description": "Get tasks from a list",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "list_id": {"type": "string", "description": "List ID"},
                    "include_closed": {"type": "boolean", "description": "Include closed tasks", "default": False},
                    "include_subtasks": {"type": "boolean", "description": "Include subtasks", "default": True}
                },
                "required": ["list_id"]
            }
        },
        {
            "name": "clickup_get_task",
            "description": "Get specific task details",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "task_id": {"type": "string", "description": "Task ID"}
                },
                "required": ["task_id"]
            }
        },
        {
            "name": "clickup_create_task",
            "description": "Create a new task",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "list_id": {"type": "string", "description": "List ID"},
                    "name": {"type": "string", "description": "Task name"},
                    "description": {"type": "string", "description": "Task description"},
                    "assignees": {"type": "array", "items": {"type": "string"}, "description": "Assignee user IDs"}
                },
                "required": ["list_id", "name"]
            }
        },
        {
            "name": "clickup_update_task",
            "description": "Update an existing task",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "task_id": {"type": "string", "description": "Task ID"},
                    "name": {"type": "string", "description": "Task name"},
                    "description": {"type": "string", "description": "Task description"},
                    "status": {"type": "string", "description": "Task status"}
                },
                "required": ["task_id"]
            }
        },
        
        # ========== Subtasks Tools ==========
        {
            "name": "clickup_get_task_with_subtasks",
            "description": "Get a task with all its subtasks included",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "task_id": {"type": "string", "description": "Parent task ID"}
                },
                "required": ["task_id"]
            }
        },
        {
            "name": "clickup_get_subtasks_only",
            "description": "Get only the subtasks of a parent task",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "parent_task_id": {"type": "string", "description": "Parent task ID"}
                },
                "required": ["parent_task_id"]
            }
        },
        {
            "name": "clickup_create_subtask",
            "description": "Create a new subtask under a parent task",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "parent_task_id": {"type": "string", "description": "Parent task ID"},
                    "name": {"type": "string", "description": "Subtask name"},
                    "description": {"type": "string", "description": "Subtask description"},
                    "assignees": {"type": "array", "items": {"type": "string"}, "description": "Assignee user IDs"},
                    "status": {"type": "string", "description": "Subtask status"},
                    "priority": {"type": "integer", "description": "Priority (1=urgent, 2=high, 3=normal, 4=low)"},
                    "due_date": {"type": "integer", "description": "Due date (Unix timestamp)"},
                    "time_estimate": {"type": "integer", "description": "Time estimate in milliseconds"}
                },
                "required": ["parent_task_id", "name"]
            }
        },
        {
            "name": "clickup_update_subtask",
            "description": "Update an existing subtask",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "subtask_id": {"type": "string", "description": "Subtask ID"},
                    "name": {"type": "string", "description": "Subtask name"},
                    "description": {"type": "string", "description": "Subtask description"},
                    "status": {"type": "string", "description": "Subtask status"},
                    "priority": {"type": "integer", "description": "Priority (1=urgent, 2=high, 3=normal, 4=low)"},
                    "due_date": {"type": "integer", "description": "Due date (Unix timestamp)"},
                    "time_estimate": {"type": "integer", "description": "Time estimate in milliseconds"},
                    "assignees_add": {"type": "array", "items": {"type": "string"}, "description": "User IDs to add as assignees"},
                    "assignees_rem": {"type": "array", "items": {"type": "string"}, "description": "User IDs to remove as assignees"}
                },
                "required": ["subtask_id"]
            }
        },
        {
            "name": "clickup_delete_subtask",
            "description": "Delete a subtask",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "subtask_id": {"type": "string", "description": "Subtask ID to delete"}
                },
                "required": ["subtask_id"]
            }
        },
        {
            "name": "clickup_move_subtask",
            "description": "Move a subtask to a different parent task",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "subtask_id": {"type": "string", "description": "Subtask ID to move"},
                    "new_parent_id": {"type": "string", "description": "New parent task ID"}
                },
                "required": ["subtask_id", "new_parent_id"]
            }
        },
        {
            "name": "clickup_convert_task_to_subtask",
            "description": "Convert a regular task to a subtask",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "task_id": {"type": "string", "description": "Task ID to convert"},
                    "parent_task_id": {"type": "string", "description": "Parent task ID"}
                },
                "required": ["task_id", "parent_task_id"]
            }
        },
        {
            "name": "clickup_convert_subtask_to_task",
            "description": "Convert a subtask to a regular task",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "subtask_id": {"type": "string", "description": "Subtask ID to convert"}
                },
                "required": ["subtask_id"]
            }
        },
        {
            "name": "clickup_analyze_subtasks",
            "description": "Analyze completion status of subtasks for a parent task",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "parent_task_id": {"type": "string", "description": "Parent task ID to analyze"}
                },
                "required": ["parent_task_id"]
            }
        }
    ]
    
    # Convert to Tool objects if available
    try:
        return [Tool(name=t["name"], description=t["description"], inputSchema=t["inputSchema"]) for t in tools]
    except:
        return tools

@server.call_tool()
async def handle_call_tool(name: str, arguments: dict):
    """Handle tool calls"""
    try:
        # Authentication Tools
        if name == "clickup_get_auth_url":
            redirect_uri = arguments.get("redirect_uri", "http://localhost:8080/callback")
            auth_url = clickup.get_auth_url(redirect_uri)
            return [TextContent(type="text", text=f"ClickUp Authorization URL:\n{auth_url}\n\nVisit this URL to authorize the application.")]
        
        elif name == "clickup_exchange_code":
            code = arguments["code"]
            redirect_uri = arguments.get("redirect_uri", "http://localhost:8080/callback")
            result = await clickup.exchange_code(code, redirect_uri)
            return [TextContent(type="text", text=f"Token exchange result:\n{json.dumps(result, indent=2)}")]
        
        elif name == "clickup_set_token":
            token = arguments["token"]
            clickup.set_access_token(token)
            return [TextContent(type="text", text="Access token set successfully!")]
        
        # Basic Tools
        elif name == "clickup_get_user":
            result = await clickup.get_authorized_user()
            return [TextContent(type="text", text=f"User Information:\n{json.dumps(result, indent=2)}")]
        
        elif name == "clickup_get_teams":
            result = await clickup.get_teams()
            return [TextContent(type="text", text=f"Teams:\n{json.dumps(result, indent=2)}")]
        
        elif name == "clickup_get_spaces":
            team_id = arguments["team_id"]
            result = await clickup.get_spaces(team_id)
            return [TextContent(type="text", text=f"Spaces:\n{json.dumps(result, indent=2)}")]
        
        elif name == "clickup_get_lists":
            space_id = arguments["space_id"]
            result = await clickup.get_folderless_lists(space_id)
            return [TextContent(type="text", text=f"Lists:\n{json.dumps(result, indent=2)}")]
        
        # Tasks Tools
        elif name == "clickup_get_tasks":
            list_id = arguments["list_id"]
            include_closed = arguments.get("include_closed", False)
            include_subtasks = arguments.get("include_subtasks", True)
            result = await clickup.get_tasks(list_id, include_closed=include_closed, include_subtasks=include_subtasks)
            return [TextContent(type="text", text=f"Tasks:\n{json.dumps(result, indent=2)}")]
        
        elif name == "clickup_get_task":
            task_id = arguments["task_id"]
            result = await clickup.get_task(task_id)
            return [TextContent(type="text", text=f"Task Details:\n{json.dumps(result, indent=2)}")]
        
        elif name == "clickup_create_task":
            list_id = arguments.pop("list_id")
            task_data = arguments
            result = await clickup.create_task(list_id, task_data)
            return [TextContent(type="text", text=f"Task Created:\n{json.dumps(result, indent=2)}")]
        
        elif name == "clickup_update_task":
            task_id = arguments.pop("task_id")
            task_data = arguments
            result = await clickup.update_task(task_id, task_data)
            return [TextContent(type="text", text=f"Task Updated:\n{json.dumps(result, indent=2)}")]
        
        # ========== Subtasks Handlers ==========
        elif name == "clickup_get_task_with_subtasks":
            task_id = arguments["task_id"]
            result = await clickup.get_task_with_subtasks(task_id)
            return [TextContent(type="text", text=f"Task with Subtasks:\n{json.dumps(result, indent=2)}")]
        
        elif name == "clickup_get_subtasks_only":
            parent_task_id = arguments["parent_task_id"]
            result = await clickup.get_subtasks_only(parent_task_id)
            return [TextContent(type="text", text=f"Subtasks:\n{json.dumps(result, indent=2)}")]
        
        elif name == "clickup_create_subtask":
            parent_task_id = arguments.pop("parent_task_id")
            subtask_data = arguments
            result = await clickup.create_subtask(parent_task_id, subtask_data)
            return [TextContent(type="text", text=f"Subtask Created:\n{json.dumps(result, indent=2)}")]
        
        elif name == "clickup_update_subtask":
            subtask_id = arguments.pop("subtask_id")
            
            # Handle assignees properly
            subtask_data = {}
            assignees_data = {}
            
            if "assignees_add" in arguments:
                assignees_data["add"] = arguments.pop("assignees_add")
            if "assignees_rem" in arguments:
                assignees_data["rem"] = arguments.pop("assignees_rem")
            
            if assignees_data:
                subtask_data["assignees"] = assignees_data
            
            # Add other fields
            subtask_data.update(arguments)
            
            result = await clickup.update_subtask(subtask_id, subtask_data)
            return [TextContent(type="text", text=f"Subtask Updated:\n{json.dumps(result, indent=2)}")]
        
        elif name == "clickup_delete_subtask":
            subtask_id = arguments["subtask_id"]
            result = await clickup.delete_subtask(subtask_id)
            return [TextContent(type="text", text=f"Subtask Deleted:\n{json.dumps(result, indent=2)}")]
        
        elif name == "clickup_move_subtask":
            subtask_id = arguments["subtask_id"]
            new_parent_id = arguments["new_parent_id"]
            result = await clickup.move_subtask_to_different_parent(subtask_id, new_parent_id)
            return [TextContent(type="text", text=f"Subtask Moved:\n{json.dumps(result, indent=2)}")]
        
        elif name == "clickup_convert_task_to_subtask":
            task_id = arguments["task_id"]
            parent_task_id = arguments["parent_task_id"]
            result = await clickup.convert_task_to_subtask(task_id, parent_task_id)
            return [TextContent(type="text", text=f"Task Converted to Subtask:\n{json.dumps(result, indent=2)}")]
        
        elif name == "clickup_convert_subtask_to_task":
            subtask_id = arguments["subtask_id"]
            result = await clickup.convert_subtask_to_task(subtask_id)
            return [TextContent(type="text", text=f"Subtask Converted to Task:\n{json.dumps(result, indent=2)}")]
        
        elif name == "clickup_analyze_subtasks":
            parent_task_id = arguments["parent_task_id"]
            result = await clickup.analyze_subtasks_completion(parent_task_id)
            
            if "error" in result:
                return [TextContent(type="text", text=f"Error: {result['error']}")]
            
            analysis_text = f"""
📊 SUBTASKS ANALYSIS
====================
Parent Task ID: {result['parent_task_id']}

📈 STATISTICS:
• Total Subtasks: {result['total_subtasks']}
• Completed: {result['completed_subtasks']}
• In Progress: {result['in_progress_subtasks']}
• Overdue: {result['overdue_subtasks']}
• Completion Rate: {result['completion_rate']}%

🎯 STATUS: {result['status'].upper()}
"""
            
            return [TextContent(type="text", text=analysis_text)]
        
        else:
            return [TextContent(type="text", text=f"Unknown tool: {name}")]
    
    except Exception as e:
        logger.error(f"Error in tool {name}: {str(e)}")
        return [TextContent(type="text", text=f"Error: {str(e)}")]

async def main():
    """Main function to run the server"""
    try:
        from mcp.server.stdio import stdio_server
        
        async with stdio_server() as (read_stream, write_stream):
            await server.run(
                read_stream,
                write_stream,
                InitializationOptions(
                    server_name="clickup-mcp",
                    server_version="1.0.0",
                    capabilities=server.get_capabilities(
                        notification_options=NotificationOptions(),
                        experimental_capabilities={},
                    ),
                ),
            )
    except Exception as e:
        print(f"Error starting server: {e}", file=sys.stderr)
        raise

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Server stopped", file=sys.stderr)
    except Exception as e:
        print(f"Server error: {e}", file=sys.stderr)
        sys.exit(1)