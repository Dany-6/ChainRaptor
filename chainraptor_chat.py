import os
import sys
import json
import time
import requests
import subprocess
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.syntax import Syntax
import google.generativeai as genai
from anthropic import Anthropic
from openai import OpenAI

# Set standard streams to utf-8 to avoid charmap errors
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')

console = Console()

# Style for prompt_toolkit
# Style was removed

class ChainRaptorTerminal:
    def __init__(self):
        self.console = Console()
        self.server_url = "http://127.0.0.1:8888"
        self.api_keys = self.load_keys()
        self.model = None
        self.chat_history = []
        
    def load_keys(self):
        try:
            with open('data/config.json', 'r') as f:
                return json.load(f)
        except:
            return {}
            
    def save_keys(self, keys):
        os.makedirs('data', exist_ok=True)
        with open('data/config.json', 'w') as f:
            json.dump(keys, f)
        self.api_keys = keys

    def setup_ai(self):
        self.console.print("\n[bold red]╔════════════════════════════════════════╗[/bold red]")
        self.console.print("[bold red]║     CHAINRAPTOR AI - TERMINAL LINK     ║[/bold red]")
        self.console.print("[bold red]╚════════════════════════════════════════╝[/bold red]\n")
        
        if not self.api_keys:
            self.console.print("[yellow]No AI providers configured. Please set one up:[/yellow]")
            provider = input("Select Provider (1: Anthropic, 2: Google, 3: OpenAI, 4: OpenRouter, 5: Local Ollama): ")
            
            if provider != "5":
                api_key = input("Enter API Key: ")
            else:
                api_key = "ollama" # Ollama doesn't need a real API key
            
            if provider == "1":
                self.api_keys["anthropic"] = api_key
                self.api_keys["active"] = "anthropic"
                self.api_keys["anthropic_model"] = "claude-3-7-sonnet-20250219"
            elif provider == "2":
                self.api_keys["google"] = api_key
                self.api_keys["active"] = "google"
                self.api_keys["google_model"] = "gemini-2.5-flash"
            elif provider == "3":
                self.api_keys["openai"] = api_key
                self.api_keys["active"] = "openai"
                self.api_keys["openai_model"] = "gpt-4o"
            elif provider == "4":
                self.api_keys["openrouter"] = api_key
                self.api_keys["active"] = "openrouter"
                self.api_keys["openrouter_model"] = "google/gemini-2.5-pro"
            elif provider == "5":
                self.api_keys["ollama"] = api_key
                self.api_keys["active"] = "ollama"
                self.console.print("[dim]Ensure Ollama is running (e.g., 'ollama run llama3')[/dim]")
                self.api_keys["ollama_model"] = "llama3"
                
            self.save_keys(self.api_keys)
            
        self.initialize_model()

    def initialize_model(self):
        active = self.api_keys.get("active")
        if active == "anthropic":
            self.model = Anthropic(api_key=self.api_keys["anthropic"])
            model_name = self.api_keys.get("anthropic_model", "claude-3-7-sonnet-20250219")
            self.console.print(f"[bold green]✓ Connected to Claude (Anthropic) - Model: {model_name}[/bold green]")
        elif active == "google":
            genai.configure(api_key=self.api_keys["google"])
            model_name = self.api_keys.get("google_model", "gemini-2.5-flash")
            self.model = genai.GenerativeModel(model_name)
            self.console.print(f"[bold green]✓ Connected to Gemini (Google) - Model: {model_name}[/bold green]")
        elif active == "openai":
            self.model = OpenAI(api_key=self.api_keys["openai"])
            model_name = self.api_keys.get("openai_model", "gpt-4o")
            self.console.print(f"[bold green]✓ Connected to GPT (OpenAI) - Model: {model_name}[/bold green]")
        elif active == "openrouter":
            self.model = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=self.api_keys["openrouter"])
            model_name = self.api_keys.get("openrouter_model", "google/gemini-2.5-pro")
            self.console.print(f"[bold green]✓ Connected to OpenRouter - Model: {model_name}[/bold green]")
        elif active == "ollama":
            self.model = OpenAI(base_url="http://localhost:11434/v1", api_key="ollama")
            model_name = self.api_keys.get("ollama_model", "llama3")
            self.console.print(f"[bold green]✓ Connected to Local Ollama - Model: {model_name}[/bold green]")

    def execute_tool(self, tool_name, params):
        self.console.print(f"\n[bold yellow]⚡ Executing Tool:[/bold yellow] {tool_name}")
        self.console.print(f"[dim]Parameters: {json.dumps(params)}[/dim]")
        
        try:
            response = requests.post(
                f"{self.server_url}/api/tools/{tool_name}", 
                json=params,
                timeout=300
            )
            result = response.json()
            
            if result.get("success"):
                self.console.print("[bold green]✓ Tool executed successfully[/bold green]")
                return result
            else:
                self.console.print(f"[bold red]❌ Tool failed: {result.get('error', 'Unknown error')}[/bold red]")
                return result
        except Exception as e:
            self.console.print(f"[bold red]❌ Connection error: {str(e)}[/bold red]")
            return {"error": str(e), "success": False}

    def execute_terminal_command(self, command):
        self.console.print(f"\n[bold yellow]🤖 The AI wants to execute the following terminal command:[/bold yellow]")
        self.console.print(f"[bold cyan]> {command}[/bold cyan]")
        
        # Ask for permission
        while True:
            choice = input("Allow this command to run? [y/N]: ").strip().lower()
            if choice in ['y', 'yes']:
                self.console.print("\n[dim]Executing...[/dim]")
                try:
                    result = subprocess.run(command, shell=True, capture_output=True, text=True, timeout=120)
                    output = result.stdout
                    if result.stderr:
                        output += "\n[STDERR]:\n" + result.stderr
                    
                    if not output.strip():
                        output = "Command executed successfully with no output."
                        
                    self.console.print("[bold green]✓ Execution complete[/bold green]")
                    return {"output": output[:3000]} # Limit output length to prevent token overflow
                except subprocess.TimeoutExpired:
                    self.console.print("[bold red]❌ Command timed out after 120s[/bold red]")
                    return {"error": "Command timed out."}
                except Exception as e:
                    self.console.print(f"[bold red]❌ Execution failed: {e}[/bold red]")
                    return {"error": f"Execution failed: {e}"}
            elif choice in ['n', 'no', '']:
                self.console.print("[yellow]Command rejected by user.[/yellow]")
                return {"error": "User denied permission to execute the command."}

    def generate_response(self, user_input):
        system_prompt = """You are ChainRaptor, an advanced AI cybersecurity platform.
You are running in a terminal environment. 
You can execute tools via the ChainRaptor server running on port 8888.
Available tools: nmap, gobuster, nuclei, prowler, trivy.

When a user asks you to scan or attack a target, you must respond with a JSON block that tells the system what tool to run.
FORMAT:
```json
{
    "action": "execute_tool",
    "tool": "nmap",
    "params": {
        "target": "example.com",
        "scan_type": "-sV"
    }
}
```

If a tool is missing or needs to be installed, OR if you need to run an arbitrary terminal command to accomplish the task, use the `execute_command` action:
```json
{
    "action": "execute_command",
    "command": "winget install nmap"
}
```

If you just want to talk to the user, respond with normal text (you can use markdown)."""

        try:
            active = self.api_keys.get("active")
            
            if active == "google":
                chat = self.model.start_chat(history=self.chat_history)
                response = chat.send_message(f"SYSTEM: {system_prompt}\n\nUSER: {user_input}")
                text = response.text
                self.chat_history.append({"role": "user", "parts": [user_input]})
                self.chat_history.append({"role": "model", "parts": [text]})
                
            elif active == "anthropic":
                messages = [{"role": "user", "content": user_input}]
                model_name = self.api_keys.get("anthropic_model", "claude-3-7-sonnet-20250219")
                response = self.model.messages.create(
                    model=model_name,
                    max_tokens=4000,
                    system=system_prompt,
                    messages=messages
                )
                text = response.content[0].text
                
            elif active == "openai":
                messages = [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_input}]
                model_name = self.api_keys.get("openai_model", "gpt-4o")
                response = self.model.chat.completions.create(
                    model=model_name,
                    messages=messages
                )
                text = response.choices[0].message.content
                
            elif active == "openrouter" or active == "ollama":
                messages = [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_input}]
                model_name = self.api_keys.get(f"{active}_model", "llama3" if active == "ollama" else "google/gemini-2.5-pro")
                response = self.model.chat.completions.create(
                    model=model_name,
                    messages=messages
                )
                text = response.choices[0].message.content

            # Check if response contains a tool execution command
            if "```json" in text and "action" in text:
                try:
                    json_str = text.split("```json")[1].split("```")[0].strip()
                    cmd = json.loads(json_str)
                    
                    if cmd.get("action") == "execute_tool":
                        tool_result = self.execute_tool(cmd["tool"], cmd["params"])
                        
                        # Send result back to AI
                        self.console.print("\n[bold cyan]Analyzing results...[/bold cyan]")
                        return self.generate_response(f"Tool executed. Results: {json.dumps(tool_result)[:2000]}... Provide a brief human-readable summary or next steps.")
                        
                    elif cmd.get("action") == "execute_command":
                        cmd_result = self.execute_terminal_command(cmd["command"])
                        
                        # Send result back to AI
                        self.console.print("\n[bold cyan]Sending terminal output to AI...[/bold cyan]")
                        return self.generate_response(f"Command executed. Results: {json.dumps(cmd_result)}. Continue your task.")
                        
                except Exception as e:
                    self.console.print(f"[bold red]Error parsing AI tool command: {e}[/bold red]")
                    
            return text

        except Exception as e:
            return f"[Error communicating with AI: {str(e)}]"

    def chat_loop(self):
        self.console.print("\n[bold]Type 'exit' to quit, 'reset' to clear API keys, '/model <name>' to change, or '/models' to list them.[/bold]\n")
        
        while True:
            try:
                self.console.print("[bold red]ChainRaptor>[/bold red] ", end="")
                user_input = input()
                
                if user_input.lower() in ['exit', 'quit']:
                    break
                elif user_input.lower().startswith('/model'):
                    parts = user_input.split()
                    if len(parts) > 1:
                        new_model = parts[1]
                        active = self.api_keys.get("active")
                        self.api_keys[f"{active}_model"] = new_model
                        self.save_keys(self.api_keys)
                        self.initialize_model()
                    else:
                        active = self.api_keys.get("active")
                        current = self.api_keys.get(f"{active}_model", "default")
                        self.console.print(f"[bold yellow]Current {active} model: {current}[/bold yellow]")
                        self.console.print("[dim]Usage: /model <model_name>[/dim]")
                    continue
                elif user_input.lower() == '/models':
                    active = self.api_keys.get("active")
                    self.console.print(f"[bold cyan]Fetching available models for {active}...[/bold cyan]")
                    try:
                        if active == "google":
                            models = [m.name.replace('models/', '') for m in genai.list_models() if 'generateContent' in m.supported_generation_methods]
                            self.console.print("\n".join([f"  - {m}" for m in models]))
                        elif active == "anthropic":
                            try:
                                models = self.model.models.list()
                                self.console.print("\n".join([f"  - {m.id}" for m in models.data]))
                            except:
                                self.console.print("  - claude-3-7-sonnet-20250219\n  - claude-3-5-sonnet-20241022\n  - claude-3-opus-20240229\n  - claude-3-haiku-20240307")
                        elif active == "openai" or active == "openrouter" or active == "ollama":
                            models = self.model.models.list()
                            self.console.print("\n".join([f"  - {m.id}" for m in models.data]))
                    except Exception as e:
                        self.console.print(f"[bold red]Could not fetch models: {e}[/bold red]")
                    continue
                elif user_input.lower() == 'reset':
                    if os.path.exists('data/config.json'):
                        os.remove('data/config.json')
                    self.api_keys = {}
                    self.console.print("[bold red]API keys cleared. Restarting AI setup...[/bold red]")
                    self.setup_ai()
                    continue
                elif not user_input.strip():
                    continue
                    
                self.console.print()
                with self.console.status("[bold cyan]Processing...[/bold cyan]", spinner="dots"):
                    response = self.generate_response(user_input)
                
                self.console.print(Panel(Markdown(response), title="ChainRaptor AI", border_style="red"))
                self.console.print()
                
            except KeyboardInterrupt:
                continue
            except EOFError:
                break

if __name__ == "__main__":
    try:
        app = ChainRaptorTerminal()
        app.setup_ai()
        app.chat_loop()
    except Exception as e:
        console.print(f"[bold red]Fatal error: {e}[/bold red]")
