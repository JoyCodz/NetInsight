from textual.app import App, ComposeResult
from textual.containers import Horizontal, VerticalScroll, Container
from textual.widgets import Header, Footer, Button, Static, LoadingIndicator, Input
from textual import work

from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich import box

from core.network import get_wifi_networks
from core.channels import get_channel_recommendations
from core.router import check_router_health
from core.packet_loss import test_packet_loss
from core.discovery import discover_devices
from core.diagnostics import run_ping

class ResultDisplay(Static):
    """A widget to display the rich output of our tools."""
    pass

class NetInsightTUI(App):
    CSS = """
    Screen {
        background: #0D1117;
    }

    #sidebar {
        width: 35;
        dock: left;
        background: #161B22;
        padding: 2;
        border-right: vkey #30363D;
    }
    
    #sidebar Button {
        width: 100%;
        height: 3;
        margin-bottom: 1;
        border: none;
        background: transparent;
        color: #8B949E;
    }

    #sidebar Button:hover {
        background: #21262D;
        color: #C9D1D9;
    }

    .active-btn {
        background: #238636 !important;
        color: #FFFFFF !important;
        text-style: bold;
    }

    #sidebar .action-btn {
        margin-top: 1;
        background: #21262D;
        color: #58A6FF;
    }

    .live-active {
        background: #A371F7 !important;
        color: #FFFFFF !important;
    }
    
    #sidebar Input {
        margin-top: 1;
        margin-bottom: 1;
        background: #0D1117;
        border: solid #30363D;
        color: #C9D1D9;
        height: 3;
    }
    #sidebar Input:focus {
        border: solid #58A6FF;
    }
    
    #content-container {
        padding: 2 4;
        width: 100%;
        height: 100%;
        align: center middle;
    }

    #main-panel {
        width: 100%;
        height: 100%;
        border: round #30363D;
        padding: 1 2;
        background: #161B22;
        overflow-y: auto;
    }

    LoadingIndicator {
        display: none;
    }
    LoadingIndicator.active {
        display: block;
    }
    ResultDisplay.hidden {
        display: none;
    }
    """

    BINDINGS = [("q", "quit", "Quit"), ("r", "refresh", "Refresh Current")]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.current_action = None
        self.ping_target = "8.8.8.8"
        self.live_timer = None
        self.is_live = False

    def action_refresh(self) -> None:
        if self.current_action:
            if not self.is_live:
                self.show_loading(True)
            self.run_current_action()

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with Horizontal():
            with VerticalScroll(id="sidebar"):
                yield Button("Wi-Fi Scanner", id="btn_wifi")
                yield Button("Channel Analyzer", id="btn_channels")
                yield Button("Router Health", id="btn_router")
                yield Button("Packet Loss", id="btn_packet_loss")
                yield Button("Device Discovery", id="btn_discover")
                
                yield Static("\n") # Spacer
                yield Input(placeholder="Ping Target (Enter)", id="input_ping")
                yield Button("↻ Refresh (R)", id="btn_refresh", classes="action-btn")
                yield Button("▶ Live Monitor: OFF", id="btn_live", classes="action-btn")

            with Container(id="content-container"):
                with VerticalScroll(id="main-panel"):
                    yield LoadingIndicator(id="loading")
                    yield ResultDisplay(
                        Panel.fit(
                            "[bold #58A6FF]Welcome to NetInsight[/]\n\n"
                            "[#8B949E]Select a module from the sidebar to begin diagnostics.\n"
                            "Use the Live Monitor to continuously track health metrics.[/]",
                            title="Dashboard",
                            border_style="#30363D",
                            box=box.ROUNDED
                        )
                    )
        yield Footer()

    def set_active_button(self, button_id):
        for btn in self.query(Button):
            if btn.id not in ["btn_refresh", "btn_live"]:
                btn.remove_class("active-btn")
        
        try:
            self.query_one(f"#{button_id}").add_class("active-btn")
        except:
            pass

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id == "input_ping":
            target = event.value.strip()
            if target:
                self.ping_target = target
                self.current_action = "ping"
                self.set_active_button("input_ping")
                if not self.is_live:
                    self.show_loading(True)
                self.run_current_action()

    def show_loading(self, show: bool):
        loading = self.query_one("#loading", LoadingIndicator)
        display = self.query_one(ResultDisplay)
        
        main_panel = self.query_one("#main-panel")
        if show:
            loading.add_class("active")
            display.add_class("hidden")
            main_panel.styles.align = ("center", "middle")
        else:
            loading.remove_class("active")
            display.remove_class("hidden")
            main_panel.styles.align = ("left", "top")

    def run_current_action(self):
        if self.current_action == "btn_wifi":
            self.run_wifi_scan()
        elif self.current_action == "btn_channels":
            self.run_channel_analysis()
        elif self.current_action == "btn_router":
            self.run_router_check()
        elif self.current_action == "btn_packet_loss":
            self.run_packet_loss_check()
        elif self.current_action == "btn_discover":
            self.run_device_discovery()
        elif self.current_action == "ping":
            self.run_ping_test(self.ping_target)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        button_id = event.button.id
        
        if button_id == "btn_refresh":
            self.action_refresh()
            return
            
        elif button_id == "btn_live":
            self.is_live = not self.is_live
            btn_live = self.query_one("#btn_live", Button)
            if self.is_live:
                btn_live.label = "⏸ Live Monitor: ON"
                btn_live.add_class("live-active")
                if self.live_timer is not None:
                    self.live_timer.stop()
                self.live_timer = self.set_interval(2.0, self.run_current_action)
            else:
                btn_live.label = "▶ Live Monitor: OFF"
                btn_live.remove_class("live-active")
                if self.live_timer is not None:
                    self.live_timer.stop()
            return

        self.current_action = button_id
        self.set_active_button(button_id)
        
        if not self.is_live:
            self.show_loading(True)
        self.run_current_action()

    @work(thread=True)
    def run_wifi_scan(self):
        networks = get_wifi_networks()
        if not networks:
            msg = Panel.fit(
                "[#D29922]No Wi-Fi networks found.[/]\n\n"
                "[#8B949E]Check that your Wi-Fi adapter is enabled and not in airplane mode.[/]",
                title="Wi-Fi Scanner", border_style="#30363D", box=box.ROUNDED
            )
            self.call_from_thread(self.update_display, msg)
            return

        table = Table(title="Available Wi-Fi Networks", show_header=True, header_style="bold #58A6FF", box=box.ROUNDED)
        table.add_column("SSID", style="#58A6FF")
        table.add_column("BSSID", style="#8B949E")
        table.add_column("Signal", justify="right")
        table.add_column("Security", style="#C9D1D9")
        table.add_column("Freq", justify="right", style="#C9D1D9")

        for net in networks:
            sig = net['signal']
            color = "#3FB950" if sig > 70 else ("#D29922" if sig > 40 else "#F85149")
            table.add_row(net['ssid'], net['bssid'], f"[{color}]{sig}[/]", net['security'], str(net['frequency']))

        self.call_from_thread(self.update_display, table)

    @work(thread=True)
    def run_channel_analysis(self):
        data = get_channel_recommendations()
        panel = Panel.fit(
            f"[bold #58A6FF]Recommended 2.4GHz Channel:[/] [bold #3FB950]{data['recommended_24ghz']}[/]\n\n"
            f"[#C9D1D9]{data['message']}[/]\n\n"
            f"[bold #8B949E]Usage Distribution:[/]\n[#C9D1D9]{data['channel_usage_24ghz']}[/]",
            title="Channel Analyzer", border_style="#30363D", box=box.ROUNDED
        )
        self.call_from_thread(self.update_display, panel)

    @work(thread=True)
    def run_router_check(self):
        data = check_router_health()
        status_color = "#3FB950" if data['healthy'] else "#F85149"
        status_text = "HEALTHY" if data['healthy'] else "DEGRADED"
        panel = Panel.fit(
            f"[#8B949E]Gateway IP:[/] [bold #58A6FF]{data['gateway']}[/]\n"
            f"[#8B949E]Latency:[/] [bold #C9D1D9]{data['latency_ms']} ms[/]\n"
            f"[#8B949E]Status:[/] [bold {status_color}]{status_text}[/]",
            title="Router Health", border_style="#30363D", box=box.ROUNDED
        )
        self.call_from_thread(self.update_display, panel)

    @work(thread=True)
    def run_packet_loss_check(self):
        data = test_packet_loss()
        color = "#3FB950" if data['status'] == "Good" else ("#D29922" if data['status'] == "Warning" else "#F85149")
        panel = Panel.fit(
            f"[#8B949E]Target:[/] [bold #58A6FF]{data['target']}[/]\n"
            f"[#8B949E]Packet Loss:[/] [bold {color}]{data['loss_percentage']}%[/]\n"
            f"[#8B949E]Status:[/] [bold {color}]{data['status']}[/]",
            title="Packet Loss Detection", border_style="#30363D", box=box.ROUNDED
        )
        self.call_from_thread(self.update_display, panel)

    @work(thread=True)
    def run_device_discovery(self):
        devices = discover_devices()
        if not devices:
            msg = Panel.fit(
                "[#D29922]No active neighbor devices found in ARP or IP caches.[/]\n\n"
                "[#8B949E]Note: This is normal if you are on a guest network with client isolation,\n"
                "or if other devices on your local network are currently asleep/inactive.[/]",
                title="Device Discovery", border_style="#30363D", box=box.ROUNDED
            )
            self.call_from_thread(self.update_display, msg)
            return
            
        table = Table(title="Discovered Devices", show_header=True, header_style="bold #3FB950", box=box.ROUNDED)
        table.add_column("IP Address", style="#58A6FF")
        table.add_column("MAC Address", style="#A371F7")
        table.add_column("Hostname", style="#D29922")
        table.add_column("Manufacturer", style="#3FB950")
        for dev in devices:
            table.add_row(dev['ip'], dev['mac'], dev.get('hostname', 'Unknown'), dev.get('vendor', 'Unknown'))
            
        self.call_from_thread(self.update_display, table)

    @work(thread=True)
    def run_ping_test(self, target):
        result = run_ping(target)
        panel = Panel(
            Text(result['output'], style="#C9D1D9"), 
            title=f"Ping Output: {target}", 
            border_style="#30363D", 
            box=box.ROUNDED
        )
        self.call_from_thread(self.update_display, panel)

    def update_display(self, renderable):
        self.show_loading(False)
        self.query_one(ResultDisplay).update(renderable)

if __name__ == "__main__":
    app = NetInsightTUI()
    app.run()
