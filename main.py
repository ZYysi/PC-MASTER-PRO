import sys, os, platform, shutil, subprocess, socket, time, json, tempfile, urllib.request, urllib.error, re, ctypes
from pathlib import Path
from datetime import datetime

try:
    import psutil
except ImportError:
    psutil = None

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QLabel,
    QPushButton, QFrame, QStackedWidget, QTextEdit, QProgressBar, QMessageBox,
    QLineEdit, QGridLayout
)

APP_NAME = "ZYysi Optimizer"
APP_VERSION = "0.6.0"
GITHUB_REPO = "ZYysi/PC-MASTER-PRO"

def run_command(args, timeout=15):
    try:
        p = subprocess.run(args, capture_output=True, text=True, timeout=timeout,
                           shell=False, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return (p.stdout or p.stderr or "").strip()
    except Exception as e:
        return f"Não foi possível executar: {e}"

def bytes_gb(n):
    return f"{n / (1024**3):.1f} GB"

class Metric(QFrame):
    def __init__(self, title, icon=""):
        super().__init__()
        self.setObjectName("metric")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 16, 18, 16)
        lay.setSpacing(7)
        self.title = QLabel(f"{icon}  {title}" if icon else title)
        self.title.setObjectName("muted")
        self.value = QLabel("--")
        self.value.setObjectName("metricValue")
        self.detail = QLabel("")
        self.detail.setObjectName("muted")
        self.progress = QProgressBar()
        self.progress.setObjectName("metricProgress")
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(6)
        lay.addWidget(self.title)
        lay.addWidget(self.value)
        lay.addWidget(self.progress)
        lay.addWidget(self.detail)

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.resize(1120, 740)
        self.setMinimumSize(900, 620)
        self.pages = QStackedWidget()
        self.logs = []
        self._build_ui()
        self.refresh()
        self.timer = QTimer(self); self.timer.timeout.connect(self.refresh); self.timer.start(2500)

    def _log(self, msg):
        line = f"[{datetime.now():%d/%m/%Y %H:%M:%S}] {msg}"
        self.logs.append(line)
        if hasattr(self, "log_view"):
            self.log_view.append(line)

    def _build_ui(self):
        shell = QWidget()
        outer = QHBoxLayout(shell)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        side = QFrame()
        side.setObjectName("sidebar")
        side.setFixedWidth(238)
        sl = QVBoxLayout(side)
        sl.setContentsMargins(18, 24, 18, 20)
        sl.setSpacing(7)

        brand = QLabel("PC MASTER\nPRO")
        brand.setObjectName("brand")
        sl.addWidget(brand)
        tagline = QLabel("CENTRAL DE CONTROLE")
        tagline.setObjectName("sideCaption")
        sl.addWidget(tagline)
        sl.addSpacing(24)

        self.nav_buttons = []
        nav = [
            ("⌂", "Visão geral", 0),
            ("✦", "Otimização", 1),
            ("⌁", "Internet e rede", 2),
            ("盾", "Segurança", 3),
            ("◈", "SCAM GUARD", 4),
            ("≡", "Registros", 5),
            ("⚙", "Configurações", 6),
            ("ⓘ", "Sobre", 7),
            ("▦", "Ferramentas Windows", 8),
        ]
        for symbol, name, idx in nav:
            b = QPushButton(f"{symbol}    {name}")
            b.setObjectName("nav")
            b.setProperty("active", idx == 0)
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda checked=False, i=idx: self.select_page(i))
            self.nav_buttons.append(b)
            sl.addWidget(b)

        sl.addStretch()
        foot = QLabel(f"ZYysi Optimizer  •  v{APP_VERSION}\nManutenção inteligente para Windows")
        foot.setObjectName("sideCaption")
        foot.setWordWrap(True)
        sl.addWidget(foot)
        outer.addWidget(side)

        content = QWidget()
        content.setObjectName("contentArea")
        cl = QVBoxLayout(content)
        cl.setContentsMargins(30, 24, 30, 24)
        cl.setSpacing(16)

        top = QHBoxLayout()
        eyebrow = QLabel("PAINEL DE CONTROLE  /  WINDOWS")
        eyebrow.setObjectName("eyebrow")
        top.addWidget(eyebrow)
        top.addStretch()
        version = QLabel(f"VERSÃO {APP_VERSION}")
        version.setObjectName("versionPill")
        top.addWidget(version)
        cl.addLayout(top)

        self.pages = QStackedWidget()
        self.logs = []
        self.pages.addWidget(self.dashboard_page())
        self.pages.addWidget(self.optimization_page())
        self.pages.addWidget(self.network_page())
        self.pages.addWidget(self.security_page())
        self.pages.addWidget(self.scam_page())
        self.pages.addWidget(self.logs_page())
        self.pages.addWidget(self.settings_page())
        self.pages.addWidget(self.about_page())
        self.pages.addWidget(self.windows_tools_page())
        cl.addWidget(self.pages, 1)
        outer.addWidget(content, 1)
        self.setCentralWidget(shell)

    def select_page(self, index):
        self.pages.setCurrentIndex(index)
        for i, button in enumerate(self.nav_buttons):
            button.setProperty("active", i == index)
            button.style().unpolish(button)
            button.style().polish(button)

    def heading(self, title, sub):
        w=QWidget(); l=QVBoxLayout(w); l.setContentsMargins(0,0,0,12)
        t=QLabel(title); t.setObjectName("heading")
        s=QLabel(sub); s.setObjectName("muted")
        l.addWidget(t); l.addWidget(s); return w

    def dashboard_page(self):
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(0, 8, 0, 0)
        l.setSpacing(16)
        l.addWidget(self.heading("Visão geral", "Acompanhe a saúde e os recursos do seu computador."))

        hero = QFrame()
        hero.setObjectName("hero")
        hl = QHBoxLayout(hero)
        hl.setContentsMargins(22, 18, 22, 18)
        left = QVBoxLayout()
        welcome = QLabel("SEU COMPUTADOR, SOB CONTROLE")
        welcome.setObjectName("eyebrow")
        title = QLabel("Tudo funcionando em sintonia.")
        title.setObjectName("heroTitle")
        desc = QLabel("Monitore os principais recursos e acesse as ferramentas de manutenção.")
        desc.setObjectName("muted")
        desc.setWordWrap(True)
        left.addWidget(welcome)
        left.addWidget(title)
        left.addWidget(desc)
        hl.addLayout(left, 1)
        l.addWidget(hero)

        grid = QGridLayout()
        grid.setSpacing(14)
        self.cpu = Metric("PROCESSADOR", "◉")
        self.ram = Metric("MEMÓRIA RAM", "▤")
        self.disk = Metric("ARMAZENAMENTO", "▱")
        self.uptime = Metric("TEMPO LIGADO", "◷")
        for i, metric in enumerate([self.cpu, self.ram, self.disk, self.uptime]):
            grid.addWidget(metric, i // 2, i % 2)
        l.addLayout(grid)

        self.health = QLabel("●  Monitoramento ativo")
        self.health.setObjectName("status")
        l.addWidget(self.health)

        actions = QHBoxLayout()
        actions.setSpacing(12)
        btn = QPushButton("▶   ANALISAR MEU PC")
        btn.setObjectName("primary")
        btn.setCursor(Qt.PointingHandCursor)
        btn.clicked.connect(self.analyze)
        actions.addWidget(btn)
        update_btn = QPushButton("↻   VERIFICAR ATUALIZAÇÕES")
        update_btn.setObjectName("secondary")
        update_btn.setCursor(Qt.PointingHandCursor)
        update_btn.clicked.connect(self.check_updates)
        actions.addWidget(update_btn)
        l.addLayout(actions)

        note = QLabel("A análise é somente de leitura. Nenhuma alteração ou exclusão será feita sem sua confirmação.")
        note.setWordWrap(True)
        note.setObjectName("muted")
        l.addWidget(note)
        l.addStretch()
        return w

    def panel(self, title, description=""):
        card = QFrame()
        card.setObjectName("panel")
        box = QVBoxLayout(card)
        box.setContentsMargins(20, 18, 20, 18)
        box.setSpacing(10)
        heading = QLabel(title)
        heading.setObjectName("sectionTitle")
        box.addWidget(heading)
        if description:
            detail = QLabel(description)
            detail.setObjectName("muted")
            detail.setWordWrap(True)
            box.addWidget(detail)
        return card, box

    def optimization_page(self):
        w = QWidget()
        l = QVBoxLayout(w)
        l.setSpacing(14)
        l.addWidget(self.heading("Central de otimização", "Analise o computador e execute manutenções seguras com sua confirmação."))

        disk_card, disk_box = self.panel("Limpeza e armazenamento",
            "Analise o espaço dos discos, remova temporários antigos e acesse as ferramentas oficiais de limpeza do Windows.")
        disk_actions = QGridLayout()
        disk_actions.setSpacing(10)
        scan_disk = QPushButton("Analisar discos")
        scan_disk.setObjectName("secondary")
        scan_disk.clicked.connect(self.analyze_disks)
        scan_temp = QPushButton("Verificar temporários")
        scan_temp.setObjectName("secondary")
        scan_temp.clicked.connect(self.scan_temp)
        clean_temp = QPushButton("Limpar temporários antigos")
        clean_temp.setObjectName("primary")
        clean_temp.clicked.connect(self.clean_temp)
        cleanmgr = QPushButton("Limpeza de Disco do Windows")
        cleanmgr.clicked.connect(lambda: self.open_windows_tool(["cleanmgr"]))
        storage = QPushButton("Sensor de Armazenamento")
        storage.clicked.connect(lambda: self.open_windows_tool(["explorer", "ms-settings:storagesense"]))
        drive_opt = QPushButton("Otimizar e desfragmentar unidades")
        drive_opt.clicked.connect(lambda: self.open_windows_tool(["dfrgui"]))
        disk_actions.addWidget(scan_disk, 0, 0)
        disk_actions.addWidget(scan_temp, 0, 1)
        disk_actions.addWidget(clean_temp, 1, 0)
        disk_actions.addWidget(cleanmgr, 1, 1)
        disk_actions.addWidget(storage, 2, 0)
        disk_actions.addWidget(drive_opt, 2, 1)
        disk_box.addLayout(disk_actions)
        self.disk_result = QTextEdit()
        self.disk_result.setReadOnly(True)
        self.disk_result.setMinimumHeight(115)
        self.disk_result.setPlaceholderText("O espaço dos discos e o resultado da limpeza aparecerão aqui.")
        disk_box.addWidget(self.disk_result)
        l.addWidget(disk_card)

        ram_card, ram_box = self.panel("Memória RAM e desempenho",
            "Identifique os aplicativos que mais consomem memória. O Windows gerencia a RAM automaticamente; encerrar processos essenciais à força pode causar falhas.")
        ram_actions = QHBoxLayout()
        ram_scan = QPushButton("Analisar uso da RAM")
        ram_scan.setObjectName("primary")
        ram_scan.clicked.connect(self.analyze_ram)
        taskmgr = QPushButton("Gerenciador de Tarefas")
        taskmgr.setObjectName("secondary")
        taskmgr.clicked.connect(lambda: self.open_windows_tool(["taskmgr"]))
        ram_actions.addWidget(ram_scan)
        ram_actions.addWidget(taskmgr)
        ram_box.addLayout(ram_actions)
        self.ram_result = QTextEdit()
        self.ram_result.setReadOnly(True)
        self.ram_result.setMinimumHeight(150)
        self.ram_result.setPlaceholderText("O consumo de RAM e os processos mais pesados aparecerão aqui.")
        ram_box.addWidget(self.ram_result)
        l.addWidget(ram_card)

        advice = QLabel("Importante: o ZYysi Optimizer não força a liberação de RAM nem encerra processos automaticamente. Feche apenas aplicativos que você reconhece e não está usando. Em SSDs, use a otimização do Windows (TRIM), não ferramentas de desfragmentação de terceiros.")
        advice.setObjectName("muted")
        advice.setWordWrap(True)
        l.addWidget(advice)
        l.addStretch()
        return w

    def analyze_disks(self):
        if not psutil:
            self.disk_result.setPlainText("A biblioteca de monitoramento não está disponível.")
            return
        lines = ["ANÁLISE DOS DISCOS", ""]
        seen = set()
        for part in psutil.disk_partitions(all=False):
            mount = part.mountpoint
            if mount in seen:
                continue
            seen.add(mount)
            try:
                usage = psutil.disk_usage(mount)
                lines.append(f"Unidade: {mount}  |  Formato: {part.fstype or 'não identificado'}")
                lines.append(f"Total: {bytes_gb(usage.total)}  |  Usado: {bytes_gb(usage.used)}  |  Livre: {bytes_gb(usage.free)}  |  Ocupação: {usage.percent:.1f}%")
                if usage.percent >= 90:
                    lines.append("Atenção: pouco espaço livre. Revise arquivos grandes e temporários.")
                lines.append("")
            except (PermissionError, OSError):
                continue
        self.disk_result.setPlainText("\\n".join(lines) if len(lines) > 2 else "Nenhuma unidade acessível foi encontrada.")
        self._log("Análise de espaço em disco executada.")

    def analyze_ram(self):
        if not psutil:
            self.ram_result.setPlainText("A biblioteca de monitoramento não está disponível.")
            return
        mem = psutil.virtual_memory()
        lines = [
            "ANÁLISE DA MEMÓRIA RAM",
            f"Total: {bytes_gb(mem.total)}",
            f"Em uso: {bytes_gb(mem.used)} ({mem.percent:.1f}%)",
            f"Disponível: {bytes_gb(mem.available)}",
            f"Memória comprometida/arquivo de paginação: {bytes_gb(psutil.swap_memory().used)} usados",
            "",
            "PROCESSOS COM MAIOR CONSUMO DE RAM:"
        ]
        processes = []
        for proc in psutil.process_iter(["pid", "name", "memory_info"]):
            try:
                info = proc.info
                rss = info["memory_info"].rss if info.get("memory_info") else 0
                processes.append((rss, info.get("name") or "Processo desconhecido", info.get("pid", "?")))
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                continue
        for rss, name, pid in sorted(processes, reverse=True)[:8]:
            lines.append(f"• {name} (PID {pid}): {bytes_gb(rss)}")
        lines += ["", "Dica: se a RAM estiver muito ocupada, salve seu trabalho e feche pelo Gerenciador de Tarefas somente os aplicativos que reconhecer e não estiver usando."]
        self.ram_result.setPlainText("\\n".join(lines))
        self._log(f"Análise de RAM executada: {mem.percent:.1f}% em uso.")

    def network_page(self):
        w = QWidget()
        l = QVBoxLayout(w)
        l.setSpacing(14)
        l.addWidget(self.heading("Internet e rede", "Teste a conectividade e observe a resposta de um destino."))
        card, box = self.panel("Teste de conectividade",
            "Informe um domínio ou endereço IP. O teste envia quatro solicitações de ping.")
        self.host = QLineEdit("1.1.1.1")
        self.host.setPlaceholderText("Ex.: 1.1.1.1 ou example.com")
        box.addWidget(QLabel("Destino"))
        box.addWidget(self.host)
        b = QPushButton("⌁   Testar conexão")
        b.setObjectName("primary")
        b.setCursor(Qt.PointingHandCursor)
        b.clicked.connect(self.ping_test)
        box.addWidget(b)
        self.net_result = QTextEdit()
        self.net_result.setReadOnly(True)
        self.net_result.setMinimumHeight(170)
        self.net_result.setPlaceholderText("O resultado do teste aparecerá aqui.")
        box.addWidget(self.net_result)
        l.addWidget(card)
        tip = QLabel("O teste mede conectividade e latência aproximada. Não altera DNS, IP ou adaptadores.")
        tip.setObjectName("muted")
        tip.setWordWrap(True)
        l.addWidget(tip)
        l.addStretch()
        return w

    def security_page(self):
        w = QWidget()
        l = QVBoxLayout(w)
        l.setSpacing(14)
        l.addWidget(self.heading("Segurança e proteção", "Consulte e utilize o Microsoft Defender do Windows."))
        card, box = self.panel("Microsoft Defender",
            "O ZYysi Optimizer utiliza o mecanismo de proteção já instalado no Windows.")
        b = QPushButton("Verificar estado da proteção")
        b.setObjectName("secondary")
        b.setCursor(Qt.PointingHandCursor)
        b.clicked.connect(self.defender_status)
        q = QPushButton("Iniciar verificação rápida")
        q.setObjectName("primary")
        q.setCursor(Qt.PointingHandCursor)
        q.clicked.connect(lambda: self.defender_scan("-ScanType QuickScan"))
        f = QPushButton("Iniciar verificação completa")
        f.setCursor(Qt.PointingHandCursor)
        f.clicked.connect(lambda: self.defender_scan("-ScanType FullScan"))
        box.addWidget(b)
        box.addWidget(q)
        box.addWidget(f)
        self.sec_result = QTextEdit()
        self.sec_result.setReadOnly(True)
        self.sec_result.setMinimumHeight(180)
        self.sec_result.setPlaceholderText("O estado e as respostas do Defender aparecerão aqui.")
        box.addWidget(self.sec_result)
        l.addWidget(card)
        tip = QLabel("As verificações podem levar algum tempo e aumentar o uso do computador. O ZYysi Optimizer não é um antivírus independente.")
        tip.setObjectName("muted")
        tip.setWordWrap(True)
        l.addWidget(tip)
        l.addStretch()
        return w

    def scam_page(self):
        w = QWidget()
        l = QVBoxLayout(w)
        l.setSpacing(14)
        l.addWidget(self.heading("SCAM GUARD", "Analise sinais básicos que podem merecer atenção em um endereço."))
        card, box = self.panel("Análise de endereço",
            "Cole o endereço completo ou o domínio que deseja verificar.")
        self.url = QLineEdit()
        self.url.setPlaceholderText("https://exemplo.com")
        box.addWidget(self.url)
        b = QPushButton("⌕   Analisar endereço")
        b.setObjectName("primary")
        b.setCursor(Qt.PointingHandCursor)
        b.clicked.connect(self.check_url)
        box.addWidget(b)
        self.scam_result = QTextEdit()
        self.scam_result.setReadOnly(True)
        self.scam_result.setMinimumHeight(180)
        self.scam_result.setPlaceholderText("Os sinais encontrados serão apresentados aqui.")
        box.addWidget(self.scam_result)
        l.addWidget(card)
        tip = QLabel("Análise heurística local. Não consulta listas globais de ameaças e não garante que um site seja seguro.")
        tip.setObjectName("muted")
        tip.setWordWrap(True)
        l.addWidget(tip)
        l.addStretch()
        return w

    def logs_page(self):
        w = QWidget()
        l = QVBoxLayout(w)
        l.addWidget(self.heading("Registros", "Histórico das ações executadas nesta sessão."))
        card, box = self.panel("Atividade recente", "Mensagens de diagnóstico e operações realizadas pelo aplicativo.")
        self.log_view = QTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setPlaceholderText("As atividades aparecerão aqui conforme você utilizar o aplicativo.")
        box.addWidget(self.log_view)
        l.addWidget(card, 1)
        return w

    def settings_page(self):
        w = QWidget()
        l = QVBoxLayout(w)
        l.addWidget(self.heading("Configurações", "Informações e preferências do aplicativo."))
        card = QFrame()
        card.setObjectName("panel")
        box = QVBoxLayout(card)
        box.setContentsMargins(20, 18, 20, 18)
        title = QLabel("Atualizações")
        title.setObjectName("sectionTitle")
        box.addWidget(title)
        box.addWidget(QLabel("Mantenha o ZYysi Optimizer atualizado para receber melhorias e correções."))
        update = QPushButton("↻   Verificar atualizações")
        update.setObjectName("primary")
        update.clicked.connect(self.check_updates)
        box.addWidget(update)
        l.addWidget(card)
        info = QFrame()
        info.setObjectName("panel")
        il = QVBoxLayout(info)
        il.setContentsMargins(20, 18, 20, 18)
        il.addWidget(QLabel("Informações da versão", objectName="sectionTitle"))
        il.addWidget(QLabel(f"Versão instalada: {APP_VERSION}"))
        il.addWidget(QLabel("Sistema: Windows 10 / Windows 11"))
        l.addWidget(info)
        l.addStretch()
        return w

    def about_page(self):
        w = QWidget()
        l = QVBoxLayout(w)
        l.addWidget(self.heading("Sobre o ZYysi Optimizer", "Uma central simples para manutenção e diagnóstico do Windows."))
        card = QFrame()
        card.setObjectName("panel")
        box = QVBoxLayout(card)
        box.setContentsMargins(24, 22, 24, 22)
        logo = QLabel("ZYysi Optimizer")
        logo.setObjectName("brand")
        box.addWidget(logo)
        box.addWidget(QLabel(f"Versão {APP_VERSION}"))
        box.addSpacing(8)
        desc = QLabel("Ferramentas de monitoramento, limpeza controlada, diagnóstico de conectividade e consulta ao Microsoft Defender.")
        desc.setWordWrap(True)
        box.addWidget(desc)
        box.addSpacing(8)
        link = QPushButton("Abrir repositório oficial no GitHub")
        link.setObjectName("secondary")
        link.clicked.connect(lambda: __import__("webbrowser").open("https://github.com/ZYysi/PC-MASTER-PRO"))
        box.addWidget(link)
        l.addWidget(card)
        l.addStretch()
        return w

    def windows_tools_page(self):
        w = QWidget()
        l = QVBoxLayout(w)
        l.setSpacing(14)
        l.addWidget(self.heading("Ferramentas do Windows", "Atalhos para utilitários oficiais do próprio sistema."))
        items = [
            ("Gerenciador de Tarefas", "Visualize processos, desempenho e aplicativos de inicialização.", ["taskmgr"]),
            ("Limpeza de Disco", "Abra a ferramenta nativa de limpeza de armazenamento.", ["cleanmgr"]),
            ("Painel de Controle", "Acesse configurações clássicas do Windows.", ["control"]),
            ("Configurações do Windows", "Abra o aplicativo moderno de configurações.", ["explorer", "ms-settings:"]),
            ("Windows Update", "Consulte atualizações e opções de atualização do Windows.", ["explorer", "ms-settings:windowsupdate"]),
            ("Informações do Sistema", "Consulte os detalhes de hardware e software.", ["msinfo32"]),
        ]
        grid = QGridLayout()
        grid.setSpacing(12)
        for index, (name, description, command) in enumerate(items):
            card, box = self.panel(name, description)
            button = QPushButton("Abrir ferramenta")
            button.setObjectName("secondary")
            button.setCursor(Qt.PointingHandCursor)
            button.clicked.connect(lambda checked=False, cmd=command: self.open_windows_tool(cmd))
            box.addWidget(button)
            grid.addWidget(card, index // 2, index % 2)
        l.addLayout(grid)
        l.addStretch()
        return w

    def open_windows_tool(self, command):
        try:
            if command[0] == "explorer":
                os.startfile(command[1])
            else:
                subprocess.Popen(command, shell=False,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            self._log("Ferramenta do Windows aberta: " + " ".join(command))
        except Exception as e:
            QMessageBox.warning(self, "Não foi possível abrir", str(e))

    def refresh(self):
        if not psutil: return
        try:
            cpu=psutil.cpu_percent(interval=None)
            mem=psutil.virtual_memory()
            disk=psutil.disk_usage(os.environ.get("SystemDrive","C:") + "\\")
            self.cpu.value.setText(f"{cpu:.0f}%"); self.cpu.detail.setText("Uso atual"); self.cpu.progress.setValue(int(cpu))
            self.ram.value.setText(f"{mem.percent:.0f}%"); self.ram.detail.setText(f"{bytes_gb(mem.used)} usados de {bytes_gb(mem.total)}"); self.ram.progress.setValue(int(mem.percent))
            self.disk.value.setText(f"{disk.percent:.0f}%"); self.disk.detail.setText(f"{bytes_gb(disk.free)} livres"); self.disk.progress.setValue(int(disk.percent))
            up=time.time()-psutil.boot_time()
            self.uptime.value.setText(f"{up/3600:.1f} h"); self.uptime.detail.setText("Desde a inicialização"); self.uptime.progress.setValue(min(100, int((up % 86400) / 864)))
        except Exception:
            pass

    def analyze(self):
        self.refresh()
        lines=["ANÁLISE BÁSICA CONCLUÍDA","",f"Sistema: {platform.system()} {platform.release()}",
               f"Arquitetura: {platform.machine()}"]
        if psutil:
            m=psutil.virtual_memory(); lines += [f"RAM disponível: {bytes_gb(m.available)}",
                 f"CPU: {psutil.cpu_percent(interval=0.4):.0f}%"]
        lines += ["","Nenhuma configuração foi modificada."]
        QMessageBox.information(self,"Análise do computador","\n".join(lines))
        self._log("Análise básica do computador executada.")

    def scan_temp(self):
        p=Path(tempfile.gettempdir()); count=0; size=0
        try:
            for f in p.rglob("*"):
                try:
                    if f.is_file():
                        st=f.stat()
                        if time.time()-st.st_mtime > 24*3600:
                            count+=1; size+=st.st_size
                except OSError: pass
            self.temp_result.setPlainText(f"Pasta analisada: {p}\nArquivos com mais de 24 horas: {count}\nEspaço estimado: {bytes_gb(size)}")
            self._log(f"Análise TEMP: {count} arquivos, {bytes_gb(size)}.")
        except Exception as e:
            self.temp_result.setPlainText(str(e))

    def clean_temp(self):
        p=Path(tempfile.gettempdir())
        reply=QMessageBox.question(self,"Confirmar limpeza",
            "Remover arquivos com mais de 24 horas da pasta TEMP do usuário?\nArquivos em uso serão ignorados.",
            QMessageBox.Yes|QMessageBox.No, QMessageBox.No)
        if reply != QMessageBox.Yes: return
        removed=0; total=0
        for f in p.rglob("*"):
            try:
                if f.is_file() and time.time()-f.stat().st_mtime > 24*3600:
                    n=f.stat().st_size; f.unlink(); removed+=1; total+=n
            except OSError: pass
        self.temp_result.setPlainText(f"Arquivos removidos: {removed}\nEspaço liberado: {bytes_gb(total)}")
        self._log(f"Limpeza TEMP: {removed} arquivos, {bytes_gb(total)} liberados.")

    def check_updates(self):
        if not getattr(sys, "frozen", False):
            QMessageBox.information(self, "Atualizações", "A verificação e instalação automática funcionam na versão executável do Windows.")
            return
        url = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"
        request = urllib.request.Request(url, headers={"User-Agent": "ZYysi-Optimizer-Updater", "Accept": "application/vnd.github+json"})
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                release = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 404:
                QMessageBox.information(self, "Atualizações", "Ainda não há uma versão publicada no GitHub. Tente novamente mais tarde.")
            else:
                QMessageBox.warning(self, "Atualizações", f"Não foi possível consultar as atualizações (HTTP {e.code}).")
            return
        except Exception as e:
            QMessageBox.warning(self, "Atualizações", f"Falha ao consultar o GitHub: {e}")
            return

        latest = str(release.get("tag_name", "")).lstrip("vV")
        def version_key(value):
            parts = re.findall(r"\d+", value)
            return tuple(int(x) for x in parts[:4]) if parts else (0,)
        if version_key(latest) <= version_key(APP_VERSION):
            QMessageBox.information(self, "Atualizações", f"Você já está usando a versão mais recente (v{APP_VERSION}).")
            return

        asset = next((a for a in release.get("assets", []) if a.get("name") == "PC_MASTER_PRO.exe"), None)
        if not asset or not asset.get("browser_download_url"):
            QMessageBox.warning(self, "Atualizações", "A versão mais recente não contém o executável esperado. Tente novamente mais tarde.")
            return
        answer = QMessageBox.question(
            self, "Atualização disponível",
            f"Nova versão v{latest} disponível.\nVersão instalada: v{APP_VERSION}\n\nDeseja baixar e instalar agora?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes
        )
        if answer != QMessageBox.Yes:
            return

        try:
            target = Path(sys.executable).resolve()
            new_file = Path(tempfile.gettempdir()) / "PC_MASTER_PRO_update.exe"
            download_request = urllib.request.Request(asset["browser_download_url"], headers={"User-Agent": "ZYysi-Optimizer-Updater"})
            with urllib.request.urlopen(download_request, timeout=60) as response, open(new_file, "wb") as output:
                shutil.copyfileobj(response, output)
            if not new_file.exists() or new_file.stat().st_size < 1_000_000:
                raise RuntimeError("O arquivo baixado parece incompleto.")
            script = Path(tempfile.gettempdir()) / "pc_master_pro_update.bat"
            target_q = str(target).replace('"', '')
            new_q = str(new_file).replace('"', '')
            script.write_text(
                '@echo off\\r\\n'
                'setlocal\\r\\n'
                'set "TARGET=' + target_q + '"\\r\\n'
                'set "NEW=' + new_q + '"\\r\\n'
                'set "BACKUP=%TARGET%.old"\\r\\n'
                'timeout /t 2 /nobreak >nul\\r\\n'
                'copy /y "%TARGET%" "%BACKUP%" >nul 2>&1\\r\\n'
                'move /y "%NEW%" "%TARGET%" >nul\\r\\n'
                'if errorlevel 1 (\\r\\n'
                '  copy /y "%BACKUP%" "%TARGET%" >nul 2>&1\\r\\n'
                '  start "" "%TARGET%"\\r\\n'
                '  exit /b 1\\r\\n'
                ')\\r\\n'
                'del "%BACKUP%" >nul 2>&1\\r\\n'
                'start "" "%TARGET%"\\r\\n'
                'del "%~f0"\\r\\n',
                encoding="ascii"
            )
            os.startfile(str(script))
            self._log(f"Atualização para v{latest} iniciada.")
            QApplication.instance().quit()
        except Exception as e:
            QMessageBox.critical(self, "Falha na atualização", f"Não foi possível instalar a atualização.\n\n{e}\n\nSe o aplicativo estiver em uma pasta protegida do Windows, mova-o para uma pasta onde você tenha permissão e tente novamente.")

    def ping_test(self):
        host=self.host.text().strip()
        if not host: return
        flag="-n" if os.name=="nt" else "-c"
        out=run_command(["ping",flag,"4",host],timeout=12)
        self.net_result.setPlainText(out or "Sem resposta.")
        self._log(f"Teste de conectividade para {host}.")

    def defender_status(self):
        ps="Get-MpComputerStatus | Select-Object AntivirusEnabled,RealTimeProtectionEnabled,AntivirusSignatureLastUpdated | Format-List"
        out=run_command(["powershell","-NoProfile","-NonInteractive","-Command",ps],timeout=20)
        self.sec_result.setPlainText(out or "Não foi possível obter o estado. Verifique se o Microsoft Defender está disponível.")
        self._log("Estado do Microsoft Defender consultado.")

    def defender_scan(self, scan_type):
        reply=QMessageBox.question(self,"Confirmar verificação",
            "Solicitar uma verificação ao Microsoft Defender? Isso pode aumentar o uso do computador.",
            QMessageBox.Yes|QMessageBox.No, QMessageBox.No)
        if reply != QMessageBox.Yes: return
        ps=f"Start-MpScan {scan_type}"
        out=run_command(["powershell","-NoProfile","-NonInteractive","-Command",ps],timeout=30)
        self.sec_result.setPlainText(out or "Solicitação enviada. Consulte a Segurança do Windows para acompanhar o andamento.")
        self._log(f"Solicitada verificação Defender: {scan_type}.")

    def check_url(self):
        from urllib.parse import urlparse
        raw=self.url.text().strip()
        if not raw:
            self.scam_result.setPlainText("Informe um endereço.")
            return
        candidate=raw if "://" in raw else "http://"+raw
        parsed=urlparse(candidate); host=(parsed.hostname or "").lower()
        flags=[]
        if parsed.scheme != "https": flags.append("O endereço não utiliza HTTPS.")
        if host.startswith("xn--") or ".xn--" in host: flags.append("Domínio internacional codificado (punycode); confira com atenção.")
        if "@" in parsed.netloc: flags.append("O endereço contém @ na parte de autoridade.")
        if len(host.split(".")) >= 5: flags.append("Muitos subdomínios podem ser usados para confundir.")
        if any(x in host for x in ["login","verify","secure","account","update","bank"]):
            flags.append("O domínio contém termos frequentemente usados em páginas de login; isso, isoladamente, não prova fraude.")
        if not host or " " in raw: flags.append("Formato de URL inválido ou incompleto.")
        result="Endereço analisado: "+raw+"\n\n"
        result += ("SINAIS DE ATENÇÃO:\n- " + "\n- ".join(flags)) if flags else "Nenhum sinal heurístico básico foi identificado."
        result += "\n\nEsta análise não confirma legitimidade. Não informe senhas ou dados bancários se houver dúvida."
        self.scam_result.setPlainText(result)
        self._log(f"Análise heurística de URL: {host or 'inválida'}.")

def main():
    app=QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet("""
      QWidget { background:#0b1220; color:#e8eef8; font-family:'Segoe UI'; font-size:10pt; }
      #sidebar { background:#080e19; border-right:1px solid #1c2a3d; }
      #brand { color:#58b8ff; font-size:22pt; font-weight:800; letter-spacing:1px; }
      #sideCaption { color:#71839c; font-size:8pt; }
      #eyebrow { color:#5daeff; font-size:8pt; font-weight:700; letter-spacing:1px; }
      #versionPill { color:#8bcaff; background:#102a43; border:1px solid #1b4c72; border-radius:12px; padding:6px 11px; font-size:8pt; font-weight:700; }
      #heading { font-size:24pt; font-weight:750; color:#f4f7fc; }
      #muted { color:#91a2b8; }
      #hero { background:#11253a; border:1px solid #1c4567; border-radius:16px; }
      #heroTitle { color:#f3f8ff; font-size:18pt; font-weight:700; }
      #metric { background:#121e2e; border:1px solid #23364d; border-radius:14px; }
      #metricValue { font-size:23pt; font-weight:750; color:#e8f4ff; }
      QProgressBar#metricProgress { background:#243448; border:0; border-radius:3px; }
      QProgressBar#metricProgress::chunk { background:#2698ed; border-radius:3px; }
      #status { background:#102b27; border:1px solid #205a4b; border-radius:9px; padding:11px 14px; color:#7de0b4; font-weight:600; }
      #panel { background:#121e2e; border:1px solid #26394f; border-radius:14px; }
      #sectionTitle { color:#f3f7fc; font-size:13pt; font-weight:700; }
      #panel QLabel { background:transparent; }
      #panel QPushButton { min-height:18px; }
      QToolTip { background:#14253a; color:#e8f4ff; border:1px solid #315477; padding:6px; }
      QProgressBar#metricProgress::chunk { background:#27a5f2; border-radius:3px; }
      #nav { background:transparent; color:#a7b6ca; border:1px solid transparent; border-radius:9px; padding:12px 13px; text-align:left; font-weight:600; }
      #nav:hover { background:#14253a; color:#eaf5ff; }
      #nav[active="true"] { background:#123454; color:#78c6ff; border:1px solid #1d527b; }
      QPushButton { background:#1a2a3e; color:#e5edf8; border:1px solid #30455f; border-radius:9px; padding:11px 14px; text-align:left; }
      QPushButton:hover { background:#243b55; border-color:#3d668b; }
      QPushButton#primary { background:#087eaa; border:1px solid #1399c9; color:white; font-weight:700; text-align:center; padding:13px 16px; }
      QPushButton#primary:hover { background:#0b94c5; }
      QPushButton#secondary { background:#172a40; border:1px solid #2a4a69; color:#b8ddfa; font-weight:650; text-align:center; padding:13px 16px; }
      QPushButton#secondary:hover { background:#203c59; }
      QLineEdit, QTextEdit { background:#0b1421; border:1px solid #2a3d54; border-radius:8px; padding:10px; selection-background-color:#12699b; }
      QLineEdit:focus, QTextEdit:focus { border:1px solid #268dca; }
      QScrollBar:vertical { background:#0b1421; width:9px; margin:0; }
      QScrollBar::handle:vertical { background:#2b4059; border-radius:4px; min-height:25px; }
      QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height:0; }
    """)
    win=MainWindow(); win.show()
    sys.exit(app.exec())

if __name__=="__main__":
    main()
