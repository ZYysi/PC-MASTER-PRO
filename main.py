import sys, os, platform, shutil, subprocess, socket, time, json, tempfile, urllib.request, urllib.error, re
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

APP_NAME = "PC MASTER PRO"
APP_VERSION = "0.2.0"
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
    def __init__(self, title):
        super().__init__()
        self.setObjectName("metric")
        lay = QVBoxLayout(self)
        self.title = QLabel(title); self.title.setObjectName("muted")
        self.value = QLabel("--"); self.value.setObjectName("metricValue")
        self.detail = QLabel(""); self.detail.setObjectName("muted")
        lay.addWidget(self.title); lay.addWidget(self.value); lay.addWidget(self.detail)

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
        shell = QWidget(); outer = QHBoxLayout(shell); outer.setContentsMargins(0,0,0,0); outer.setSpacing(0)
        side = QFrame(); side.setObjectName("sidebar"); side.setFixedWidth(220)
        sl = QVBoxLayout(side); sl.setContentsMargins(18,22,18,18)
        brand = QLabel("PC MASTER\nPRO"); brand.setObjectName("brand"); sl.addWidget(brand)
        sl.addSpacing(18)
        nav = [("Visão geral",0),("Otimização",1),("Internet e rede",2),("Segurança",3),("SCAM GUARD",4),("Registros",5)]
        for name, idx in nav:
            b = QPushButton(name); b.setObjectName("nav"); b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda checked=False, i=idx: self.pages.setCurrentIndex(i))
            sl.addWidget(b)
        sl.addStretch()
        sl.addWidget(QLabel(f"Manutenção segura • v{APP_VERSION}", objectName="muted"))
        outer.addWidget(side)
        content = QWidget(); cl = QVBoxLayout(content); cl.setContentsMargins(26,22,26,22)
        self.pages.addWidget(self.dashboard_page())
        self.pages.addWidget(self.optimization_page())
        self.pages.addWidget(self.network_page())
        self.pages.addWidget(self.security_page())
        self.pages.addWidget(self.scam_page())
        self.pages.addWidget(self.logs_page())
        cl.addWidget(self.pages)
        outer.addWidget(content,1)
        self.setCentralWidget(shell)

    def heading(self, title, sub):
        w=QWidget(); l=QVBoxLayout(w); l.setContentsMargins(0,0,0,12)
        t=QLabel(title); t.setObjectName("heading")
        s=QLabel(sub); s.setObjectName("muted")
        l.addWidget(t); l.addWidget(s); return w

    def dashboard_page(self):
        w=QWidget(); l=QVBoxLayout(w)
        l.addWidget(self.heading("Visão geral", "Resumo do estado atual do computador"))
        grid=QGridLayout(); grid.setSpacing(12)
        self.cpu=Metric("PROCESSADOR"); self.ram=Metric("MEMÓRIA RAM")
        self.disk=Metric("ARMAZENAMENTO"); self.uptime=Metric("TEMPO LIGADO")
        for i,m in enumerate([self.cpu,self.ram,self.disk,self.uptime]): grid.addWidget(m,i//2,i%2)
        l.addLayout(grid)
        self.health=QLabel("Monitoramento ativo"); self.health.setObjectName("status")
        l.addWidget(self.health)
        btn=QPushButton("ANALISAR MEU PC"); btn.setObjectName("primary"); btn.clicked.connect(self.analyze)
        l.addWidget(btn)
        update_btn=QPushButton("VERIFICAR ATUALIZAÇÕES")
        update_btn.clicked.connect(self.check_updates)
        l.addWidget(update_btn)
        note=QLabel("A análise é somente de leitura. Nenhuma alteração ou exclusão será feita sem sua confirmação.")
        note.setWordWrap(True); note.setObjectName("muted"); l.addWidget(note); l.addStretch()
        return w

    def optimization_page(self):
        w=QWidget(); l=QVBoxLayout(w)
        l.addWidget(self.heading("Otimização do PC", "Ferramentas de diagnóstico e limpeza controlada"))
        l.addWidget(QLabel("Arquivos temporários do usuário"))
        scan=QPushButton("Verificar espaço temporário"); scan.clicked.connect(self.scan_temp); l.addWidget(scan)
        clean=QPushButton("Limpar arquivos temporários selecionados"); clean.clicked.connect(self.clean_temp); l.addWidget(clean)
        l.addWidget(QLabel("A limpeza remove somente arquivos temporários antigos da pasta TEMP do usuário. Arquivos em uso serão ignorados."))
        self.temp_result=QTextEdit(); self.temp_result.setReadOnly(True); self.temp_result.setMaximumHeight(170); l.addWidget(self.temp_result)
        l.addWidget(QLabel("Programas de inicialização"))
        startup=QPushButton("Abrir Gerenciador de Tarefas do Windows"); startup.clicked.connect(lambda: run_command(["taskmgr"])); l.addWidget(startup)
        l.addStretch(); return w

    def network_page(self):
        w=QWidget(); l=QVBoxLayout(w)
        l.addWidget(self.heading("Internet e rede", "Testes básicos de conectividade"))
        self.host=QLineEdit("1.1.1.1"); self.host.setPlaceholderText("Host ou endereço IP")
        l.addWidget(QLabel("Destino para teste de latência")); l.addWidget(self.host)
        b=QPushButton("Testar conexão"); b.clicked.connect(self.ping_test); l.addWidget(b)
        self.net_result=QTextEdit(); self.net_result.setReadOnly(True); l.addWidget(self.net_result)
        tip=QLabel("O teste mede conectividade e latência aproximada. Não altera DNS, IP ou adaptadores.")
        tip.setObjectName("muted"); tip.setWordWrap(True); l.addWidget(tip); l.addStretch(); return w

    def security_page(self):
        w=QWidget(); l=QVBoxLayout(w)
        l.addWidget(self.heading("Segurança", "Consulta ao Microsoft Defender"))
        b=QPushButton("Verificar estado do Microsoft Defender"); b.clicked.connect(self.defender_status); l.addWidget(b)
        q=QPushButton("Solicitar verificação rápida"); q.clicked.connect(lambda: self.defender_scan("-ScanType QuickScan")); l.addWidget(q)
        f=QPushButton("Solicitar verificação completa"); f.clicked.connect(lambda: self.defender_scan("-ScanType FullScan")); l.addWidget(f)
        self.sec_result=QTextEdit(); self.sec_result.setReadOnly(True); l.addWidget(self.sec_result)
        tip=QLabel("As verificações são solicitadas ao Microsoft Defender instalado no Windows. O PC MASTER PRO não é um antivírus independente.")
        tip.setWordWrap(True); tip.setObjectName("muted"); l.addWidget(tip); l.addStretch(); return w

    def scam_page(self):
        w=QWidget(); l=QVBoxLayout(w)
        l.addWidget(self.heading("SCAM GUARD", "Análise preliminar de sinais comuns de golpes"))
        self.url=QLineEdit(); self.url.setPlaceholderText("Cole um endereço de site (URL)")
        l.addWidget(self.url)
        b=QPushButton("Analisar endereço"); b.clicked.connect(self.check_url); l.addWidget(b)
        self.scam_result=QTextEdit(); self.scam_result.setReadOnly(True); l.addWidget(self.scam_result)
        tip=QLabel("Análise heurística local. Não consulta listas globais de ameaças e não garante que um site seja seguro.")
        tip.setWordWrap(True); tip.setObjectName("muted"); l.addWidget(tip); l.addStretch(); return w

    def logs_page(self):
        w=QWidget(); l=QVBoxLayout(w)
        l.addWidget(self.heading("Registros", "Histórico de ações realizadas pelo aplicativo"))
        self.log_view=QTextEdit(); self.log_view.setReadOnly(True); l.addWidget(self.log_view)
        return w

    def refresh(self):
        if not psutil: return
        try:
            cpu=psutil.cpu_percent(interval=None)
            mem=psutil.virtual_memory()
            disk=psutil.disk_usage(os.environ.get("SystemDrive","C:") + "\\")
            self.cpu.value.setText(f"{cpu:.0f}%"); self.cpu.detail.setText("Uso atual")
            self.ram.value.setText(f"{mem.percent:.0f}%"); self.ram.detail.setText(f"{bytes_gb(mem.used)} usados de {bytes_gb(mem.total)}")
            self.disk.value.setText(f"{disk.percent:.0f}%"); self.disk.detail.setText(f"{bytes_gb(disk.free)} livres")
            up=time.time()-psutil.boot_time()
            self.uptime.value.setText(f"{up/3600:.1f} h"); self.uptime.detail.setText("Desde a inicialização")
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
        request = urllib.request.Request(url, headers={"User-Agent": "PC-MASTER-PRO-Updater", "Accept": "application/vnd.github+json"})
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
            parts = re.findall(r"\\d+", value)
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
            download_request = urllib.request.Request(asset["browser_download_url"], headers={"User-Agent": "PC-MASTER-PRO-Updater"})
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
      QWidget { background:#101722; color:#e8eef7; font-family:'Segoe UI'; font-size:10pt; }
      #sidebar { background:#0b111a; border-right:1px solid #243244; }
      #brand { color:#58b8ff; font-size:22pt; font-weight:800; }
      #heading { font-size:23pt; font-weight:700; color:#f4f7fb; }
      #muted { color:#91a2b8; }
      #metric { background:#182433; border:1px solid #293b50; border-radius:12px; padding:12px; }
      #metricValue { font-size:24pt; font-weight:700; color:#63d6ad; }
      #status { background:#143329; border:1px solid #23664e; border-radius:8px; padding:12px; color:#8be5bd; }
      QPushButton { background:#223247; border:1px solid #344b66; border-radius:8px; padding:11px 14px; text-align:left; }
      QPushButton:hover { background:#2b4059; }
      QPushButton#nav { background:transparent; border:0; padding:12px; text-align:left; }
      QPushButton#nav:hover { background:#1a2939; }
      QPushButton#primary { background:#087e69; border:0; font-weight:700; text-align:center; padding:15px; }
      QPushButton#primary:hover { background:#0a967d; }
      QLineEdit, QTextEdit { background:#0c131d; border:1px solid #2b3d52; border-radius:7px; padding:9px; }
    """)
    win=MainWindow(); win.show()
    sys.exit(app.exec())

if __name__=="__main__":
    main()
