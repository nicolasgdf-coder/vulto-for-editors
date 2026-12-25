// Vulto for Editors para Windows: janela própria, painel do Instagram, ícone perto do relógio e avisos.
// O trabalho é feito pelo servidor.py, ligado escondido.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Net;
using System.Net.Sockets;
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;
using System.Security;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using System.Web.Script.Serialization;
using System.Windows.Forms;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;
using Microsoft.Win32;
using Windows.Data.Xml.Dom;
using Windows.UI.Notifications;

[assembly: AssemblyTitle("Vulto for Editors")]
[assembly: AssemblyProduct("Vulto for Editors")]
[assembly: AssemblyVersion("1.4.1.0")]

static class Programa
{
    public const string Nome = "Vulto for Editors";
    public static readonly string Dados = Environment.GetEnvironmentVariable("VULTO_ED_DADOS") ?? Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile), ".vulto-editors");
    public static readonly string Porta = Environment.GetEnvironmentVariable("VULTO_ED_PORTA") ?? "8766";
    public static readonly string Casa = "http://127.0.0.1:" + Porta + "/";
    public static EventWaitHandle Abrir, Sair;

    [DllImport("user32.dll")] static extern bool AllowSetForegroundWindow(int pid);

    [STAThread]
    static int Main(string[] args)
    {
        ServicePointManager.DefaultConnectionLimit = 12;
        bool primeiro;
        Abrir = new EventWaitHandle(false, EventResetMode.AutoReset, "VultoEditors-abrir-" + Porta);
        Sair = new EventWaitHandle(false, EventResetMode.AutoReset, "VultoEditors-sair-" + Porta);
        using (var unico = new Mutex(false, "VultoEditors-unico-" + Porta))
        {
            try { primeiro = unico.WaitOne(0); } catch (AbandonedMutexException) { primeiro = true; }
            if (args.Contains("--sair"))
            {
                if (!primeiro)
                {
                    Sair.Set();
                    try { if (!unico.WaitOne(20000)) return 1; } catch (AbandonedMutexException) { }
                }
                Servidor.Desligar();
                return 0;
            }
            bool escondida = args.Contains("--escondido"); // ligou junto com o Windows
            if (!primeiro) { if (!escondida) { AllowSetForegroundWindow(-1); Abrir.Set(); } return 0; }
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            Application.Run(new Janela(escondida));
            unico.ReleaseMutex();
        }
        return 0;
    }
}

static class Servidor
{
    public static object Pedir(string rota, object corpo, int limite = 8000)
    {
        var r = (HttpWebRequest)WebRequest.Create(Programa.Casa + "api/" + rota);
        r.Proxy = null; r.Timeout = r.ReadWriteTimeout = limite;
        r.Headers["X-Vulto"] = File.ReadAllText(Path.Combine(Programa.Dados, "painel.key")).Trim();
        var j = new JavaScriptSerializer { MaxJsonLength = int.MaxValue };
        if (corpo != null)
        {
            var b = Encoding.UTF8.GetBytes(j.Serialize(corpo));
            r.Method = "POST"; r.ContentType = "application/json"; r.ContentLength = b.Length;
            using (var s = r.GetRequestStream()) s.Write(b, 0, b.Length);
        }
        using (var x = r.GetResponse()) using (var s = new StreamReader(x.GetResponseStream(), Encoding.UTF8)) return j.DeserializeObject(s.ReadToEnd());
    }

    public static bool Vivo()
    {
        try { return ((Dictionary<string, object>)Pedir("fila", null)).ContainsKey("itens"); } catch { return false; }
    }

    public static void Desligar()
    {
        if (!Vivo()) return;
        try { Pedir("desligar", new object()); } catch { }
        for (int i = 0; i < 40 && Vivo(); i++) Thread.Sleep(200);
        Thread.Sleep(400);
    }

    public static string Python()
    {
        var p = "";
        foreach (var raiz in new[] { Registry.CurrentUser, Registry.LocalMachine })
            using (var k = raiz.OpenSubKey(@"Software\Python\PythonCore"))
                if (k != null)
                    foreach (var v in k.GetSubKeyNames().Where(x => { Version n; return Version.TryParse(x, out n) && n >= new Version(3, 12); }))
                        using (var i = k.OpenSubKey(v + @"\InstallPath"))
                        {
                            var pasta = i == null ? null : i.GetValue(null) as string;
                            if (pasta != null && File.Exists(p = Path.Combine(pasta, "python.exe"))) return p;
                        }
        return null;
    }

    public static Process Ligar()
    {
        var pasta = Path.Combine(Application.StartupPath, "programa");
        var py = Python();
        if (py == null) throw new Exception("Falta o Python 3.12 neste computador.");
        var como = new ProcessStartInfo(py, "-B servidor.py --sem-navegador --registro") { WorkingDirectory = pasta, UseShellExecute = false, CreateNoWindow = true };
        como.EnvironmentVariables["VULTO_ED_EXE"] = Application.ExecutablePath; // é este programa que o firewall libera
        return Process.Start(como);
    }
}

// A única porta que a rede alcança. Só repassa os bytes, ainda cifrados, para o servidor.py, que escuta apenas dentro do PC.
static class Celular
{
    static readonly int Fora = int.Parse(Environment.GetEnvironmentVariable("VULTO_ED_PORTA_CEL") ?? "8767");
    static readonly SemaphoreSlim vagas = new SemaphoreSlim(64);
    static TcpListener porta;

    // só abre quando o servidor diz que há celular conectado ou esperando, e que o firewall já foi liberado pela pessoa
    public static void Ajustar(bool quer)
    {
        if (quer == (porta != null)) return;
        if (!quer) { var velha = porta; porta = null; velha.Stop(); return; }
        var p = new TcpListener(Environment.GetEnvironmentVariable("VULTO_ED_SEM_FIREWALL") == null ? IPAddress.Any : IPAddress.Loopback, Fora) { ExclusiveAddressUse = true };
        try { p.Start(); } catch (SocketException) { return; } // ocupada: tenta de novo na próxima olhada
        porta = p;
        Task.Run(() => Receber(p));
    }

    static async Task Receber(TcpListener p)
    {
        while (porta == p)
        {
            TcpClient c = null;
            try { c = await p.AcceptTcpClientAsync(); } catch (ObjectDisposedException) { return; } catch (SocketException) { }
            if (c == null) { await Task.Delay(200); continue; }
            var sem = Passar(c);
        }
    }

    static bool DaRede(IPAddress ip)
    {
        var b = ip.GetAddressBytes();
        return b.Length == 4 && (b[0] == 10 || b[0] == 127 || b[0] == 192 && b[1] == 168 || b[0] == 172 && b[1] >= 16 && b[1] < 32 || b[0] == 100 && b[1] >= 64 && b[1] < 128);
    }

    static async Task Passar(TcpClient celular)
    {
        using (celular)
        {
            if (!vagas.Wait(0)) return;
            try
            {
                if (!DaRede(((IPEndPoint)celular.Client.RemoteEndPoint).Address)) return;
                using (var pc = new TcpClient())
                {
                    celular.NoDelay = pc.NoDelay = true;
                    await pc.ConnectAsync(IPAddress.Loopback, Fora + 1);
                    Task ida = Copiar(celular, pc), volta = Copiar(pc, celular);
                    if (await Task.WhenAny(ida, volta) == ida) await Task.WhenAny(volta, Task.Delay(60000));
                    else await Task.WhenAny(ida, Task.Delay(2000)); // dá tempo de o fim da resposta chegar
                }
            }
            catch (Exception) { } // o celular saiu do Wi-Fi no meio
            finally { vagas.Release(); }
        }
    }

    static async Task Copiar(TcpClient de, TcpClient para)
    {
        try { await de.GetStream().CopyToAsync(para.GetStream(), 65536); } catch (Exception) { }
        try { para.Client.Shutdown(SocketShutdown.Send); } catch (Exception) { }
    }
}

class Janela : Form
{
    static readonly Color Fundo = Color.FromArgb(9, 9, 10), Lado = Color.FromArgb(21, 21, 23), Claro = Color.FromArgb(244, 244, 246), Fraco = Color.FromArgb(164, 164, 174);
    const int LarguraInsta = 1375; // o Instagram pensa que a tela tem esta largura, mesmo no painel estreito
    readonly NotifyIcon icone = new NotifyIcon();
    readonly ToolStripMenuItem pausar = new ToolStripMenuItem("Pausar fila") { Enabled = false };
    readonly Label espera = new Label { Text = "Ligando o Vulto for Editors…", Dock = DockStyle.Fill, TextAlign = ContentAlignment.MiddleCenter, Font = new Font("Segoe UI", 15), ForeColor = Claro };
    readonly Dictionary<int, string> antes = new Dictionary<int, string>();
    readonly List<DateTime> quedas = new List<DateTime>();
    readonly Panel lateral = new Panel { Dock = DockStyle.Right, BackColor = Lado, Visible = false };
    readonly Label tituloInsta = new Label { Dock = DockStyle.Fill, TextAlign = ContentAlignment.MiddleLeft, ForeColor = Claro, Font = new Font("Segoe UI Semibold", 10) };
    readonly Button fecharInsta = new Button { Text = "Fechar", Dock = DockStyle.Right, FlatStyle = FlatStyle.Flat, ForeColor = Fraco, Font = new Font("Segoe UI", 9) };
    float k { get { return Math.Max(96, GetDpiForWindow(Handle)) / 96f; } } // escala do monitor onde a janela está, não a do sistema
    WebView2 tela, insta;
    Process servidor;
    readonly List<ToastNotification> recados = new List<ToastNotification>(); // guardados para o clique continuar valendo
    bool ligada, editando, saindo, conhecida, avisei, escondida, comecou, pronta;
    string destino = "", rodada = "";

    [DllImport("dwmapi.dll")] static extern int DwmSetWindowAttribute(IntPtr h, int a, ref int v, int t);
    [DllImport("user32.dll")] static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] static extern uint GetDpiForWindow(IntPtr h);

    public Janela(bool escondida)
    {
        this.escondida = escondida;
        Text = Programa.Nome; BackColor = Fundo; Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        AutoScaleMode = AutoScaleMode.Dpi;
        var area = Screen.FromPoint(Cursor.Position).WorkingArea;
        StartPosition = FormStartPosition.Manual; Location = area.Location;
        Size = new Size(Math.Min((int)(1360 * k), area.Width), Math.Min((int)(880 * k), area.Height));
        MinimumSize = new Size(Math.Min((int)(620 * k), area.Width), Math.Min((int)(480 * k), area.Height));
        Location = new Point(area.X + (area.Width - Width) / 2, area.Y + (area.Height - Height) / 2);

        var barra = new Panel { Dock = DockStyle.Top, Height = (int)(42 * k), BackColor = Lado, Padding = new Padding((int)(14 * k), 0, (int)(6 * k), 0) };
        fecharInsta.FlatAppearance.BorderSize = 0; fecharInsta.Width = (int)(74 * k);
        fecharInsta.Click += (s, e) => Painel(false, null);
        barra.Controls.Add(tituloInsta); barra.Controls.Add(fecharInsta);
        lateral.Width = (int)(430 * k); lateral.Controls.Add(barra);
        Controls.Add(espera); Controls.Add(lateral);

        var menu = new ContextMenuStrip();
        menu.Items.Add("Abrir o Vulto for Editors", null, (s, e) => Mostrar(null)).Font = new Font(menu.Font, FontStyle.Bold);
        menu.Items.Add(pausar);
        menu.Items.Add(new ToolStripSeparator());
        menu.Items.Add("Sair", null, (s, e) => PedirSair());
        pausar.Click += async (s, e) =>
        {
            pausar.Enabled = false; bool quer = !ligada;
            try { await Task.Run(() => Servidor.Pedir("ligar", new { ligada = quer })); } catch { }
            await Olhar();
        };
        icone.Icon = Icon; icone.Text = Programa.Nome; icone.ContextMenuStrip = menu; icone.Visible = true;
        icone.MouseClick += (s, e) => { if (e.Button == MouseButtons.Left) Mostrar(null); };
        icone.BalloonTipClicked += (s, e) => Mostrar(destino);
        FormClosing += (s, e) =>
        {
            if (saindo || e.CloseReason == CloseReason.WindowsShutDown) return;
            e.Cancel = true; Hide();
            if (!avisei) { avisei = true; Avisar("O Vulto for Editors continua ligado", "A fila segue em segundo plano. Para abrir, pausar ou sair, use o ícone perto do relógio.", null); }
        };
        Load += async (s, e) => { if (!comecou) await Comecar(); };
        Resize += (s, e) => Medir();
        new Thread(Ouvir) { IsBackground = true }.Start();
    }

    // escondida: só o ícone perto do relógio, a fila e os avisos. A tela é montada quando a pessoa abrir
    protected override void SetVisibleCore(bool v)
    {
        if (v && escondida)
        {
            v = false;
            if (!IsHandleCreated) CreateHandle();
            if (!comecou) { comecou = true; BeginInvoke((Action)(async () => await Comecar())); }
        }
        base.SetVisibleCore(v);
    }

    protected override void OnHandleCreated(EventArgs e)
    {
        base.OnHandleCreated(e);
        int sim = 1; DwmSetWindowAttribute(Handle, 20, ref sim, 4);
    }

    // recados de outro exe igual: "abrir" (clicou no atalho de novo) ou "sair" (instalador)
    void Ouvir()
    {
        while (true)
        {
            int n = WaitHandle.WaitAny(new WaitHandle[] { Programa.Abrir, Programa.Sair });
            try { BeginInvoke((Action)(() => { if (n == 0) Mostrar(null); else Fechar(); })); } catch (InvalidOperationException) { Thread.Sleep(300); (n == 0 ? Programa.Abrir : Programa.Sair).Set(); }
        }
    }

    async void Mostrar(string rota)
    {
        bool montar = escondida && pronta; escondida = false;
        Show(); if (WindowState == FormWindowState.Minimized) WindowState = FormWindowState.Normal;
        Activate(); SetForegroundWindow(Handle);
        if (!string.IsNullOrEmpty(rota) && tela != null && tela.CoreWebView2 != null) await tela.CoreWebView2.ExecuteScriptAsync("location.hash=" + new JavaScriptSerializer().Serialize(rota));
        if (montar) try { await AbrirTela(rota); } catch (Exception x) { NaoLigou(x); }
    }

    // aviso de entrega: fica na tela até a pessoa fechar, e depois na central de notificações
    [MethodImpl(MethodImplOptions.NoInlining)]
    void Lembrar(string titulo, string texto, string rota)
    {
        var x = new XmlDocument();
        x.LoadXml("<toast scenario=\"reminder\" launch=\"abrir\"><visual><binding template=\"ToastGeneric\"><text>" + SecurityElement.Escape(titulo) + "</text><text>" + SecurityElement.Escape(texto) + "</text></binding></visual><actions><action content=\"Ver no calendário\" arguments=\"abrir\"/><action activationType=\"system\" content=\"Ok\" arguments=\"dismiss\"/></actions><audio src=\"ms-winsoundevent:Notification.Reminder\"/></toast>");
        var quem = ToastNotificationManager.CreateToastNotifier("Vulto.Editors"); // nome e ícone registrados pelo instalador
        var pode = NotificationSetting.Enabled;
        try { pode = quem.Setting; } catch { } // o Windows só sabe responder depois do primeiro aviso
        if (pode != NotificationSetting.Enabled) throw new Exception("avisos desligados no Windows");
        var t = new ToastNotification(x);
        t.Activated += (s, e) => { try { BeginInvoke((Action)(() => Mostrar(rota))); } catch (InvalidOperationException) { } };
        quem.Show(t); recados.Add(t);
    }

    async Task Entregas()
    {
        Dictionary<string, object> a = null;
        try { a = ((Dictionary<string, object>)await Task.Run(() => Servidor.Pedir("avisos", new object())))["aviso"] as Dictionary<string, object>; } catch { }
        if (a == null || saindo) return;
        string titulo = (string)a["titulo"], texto = (string)a["texto"];
        try { Lembrar(titulo, texto, "#calendario"); } catch { Avisar(titulo, texto, "#calendario"); }
    }

    void Avisar(string titulo, string texto, string rota) { destino = rota; icone.ShowBalloonTip(8000, titulo, texto, ToolTipIcon.None); }

    async Task Comecar()
    {
        comecou = true;
        try
        {
            if (!await Task.Run(() => Servidor.Vivo())) await Ligar();
            pronta = true;
            if (!escondida) await AbrirTela(null);
        }
        catch (Exception x) { NaoLigou(x); return; }
        Atender();
        while (!saindo) { await Olhar(); await Entregas(); await Task.Delay(4000); }
    }

    void NaoLigou(Exception x)
    {
        if (saindo) return;
        MessageBox.Show(this, "O Vulto for Editors não conseguiu ligar.\n\n" + x.Message, Programa.Nome, MessageBoxButtons.OK, MessageBoxIcon.Warning);
        Fechar();
    }

    async Task Ligar()
    {
        Directory.CreateDirectory(Programa.Dados);
        servidor = Servidor.Ligar();
        for (int i = 0; i < 100; i++)
        {
            if (servidor.HasExited) break;
            if (await Task.Run(() => Servidor.Vivo())) return;
            await Task.Delay(300);
        }
        var log = Path.Combine(Programa.Dados, "editors.log"); string fim = "";
        try { using (var f = new StreamReader(new FileStream(log, FileMode.Open, FileAccess.Read, FileShare.ReadWrite))) fim = f.ReadToEnd().Trim().Split('\n').Last().Trim(); } catch { }
        throw new Exception(fim + "\n\nOs detalhes estão em " + log);
    }

    static void Trancar(CoreWebView2 c) { var s = c.Settings; s.AreDevToolsEnabled = s.IsStatusBarEnabled = s.IsPasswordAutosaveEnabled = s.IsGeneralAutofillEnabled = false; }

    async Task AbrirTela(string rota)
    {
        tela = new WebView2 { Dock = DockStyle.Fill, DefaultBackgroundColor = Fundo };
        Controls.Add(tela); espera.BringToFront(); // escondida, ela nunca terminaria de carregar
        try { await tela.EnsureCoreWebView2Async(await CoreWebView2Environment.CreateAsync(null, Path.Combine(Programa.Dados, "janela"))); }
        catch (WebView2RuntimeNotFoundException) { throw new Exception("Falta o WebView2, que normalmente já vem no Windows. Instale pelo site da Microsoft: go.microsoft.com/fwlink/p/?LinkId=2124703"); }
        var c = tela.CoreWebView2; Trancar(c);
        c.PermissionRequested += (s, e) => { 
            // microfone: só para a tela do próprio app, que fala de lembretes por voz
            e.State = e.PermissionKind == CoreWebView2PermissionKind.Microphone && e.Uri.StartsWith(Programa.Casa) ? CoreWebView2PermissionState.Allow
                : e.PermissionKind == CoreWebView2PermissionKind.ClipboardRead ? CoreWebView2PermissionState.Deny : e.State;
        };
        // nada de fora abre aqui dentro: vai para o navegador da pessoa
        c.NewWindowRequested += (s, e) => { e.Handled = true; Fora(e.Uri); };
        c.NavigationStarting += (s, e) => { if (!e.Uri.StartsWith(Programa.Casa)) { e.Cancel = true; if (e.IsUserInitiated) Fora(e.Uri); } };
        c.NavigationCompleted += (s, e) => { espera.Visible = false; tela.BringToFront(); };
        c.ProcessFailed += (s, e) => { try { c.Reload(); } catch { } };
        c.Navigate(Programa.Casa + rota);
    }

    static void Fora(string u)
    {
        Uri x; if (Uri.TryCreate(u, UriKind.Absolute, out x) && (x.Scheme == "https" || x.Scheme == "http")) Process.Start(new ProcessStartInfo(x.AbsoluteUri) { UseShellExecute = true });
    }

    // ---------- painel do Instagram ----------
    static bool DoInstagram(string u)
    {
        Uri x; if (!Uri.TryCreate(u, UriKind.Absolute, out x)) return false;
        return x.Scheme == "https" && (x.Host == "instagram.com" || x.Host.EndsWith(".instagram.com") || x.Host == "facebook.com" || x.Host.EndsWith(".facebook.com"));
    }

    async Task PrepararInsta()
    {
        if (insta != null) return;
        var v = new WebView2 { Dock = DockStyle.Fill, DefaultBackgroundColor = Color.Black };
        lateral.Controls.Add(v); v.BringToFront();
        // pasta própria: o login do Instagram fica só neste computador, separado do resto
        var op = new CoreWebView2EnvironmentOptions("--disable-features=CalculateNativeWinOcclusion");
        await v.EnsureCoreWebView2Async(await CoreWebView2Environment.CreateAsync(null, Path.Combine(Programa.Dados, "instagram"), op));
        var c = v.CoreWebView2; Trancar(c); c.IsMuted = true;
        c.NewWindowRequested += (s, e) => { e.Handled = true; if (DoInstagram(e.Uri)) c.Navigate(e.Uri); else if (e.IsUserInitiated) Fora(e.Uri); };
        c.NavigationStarting += (s, e) => { if (!DoInstagram(e.Uri) && e.Uri != "about:blank") { e.Cancel = true; if (e.IsUserInitiated) Fora(e.Uri); } };
        c.PermissionRequested += (s, e) => { e.State = CoreWebView2PermissionState.Deny; };
        insta = v;
    }

    bool robo;
    void Painel(bool aberto, string modo)
    {
        if (aberto)
        {
            robo = modo == "robo"; fecharInsta.Visible = !robo;
            tituloInsta.Text = robo ? "Instagram, olhando perfis" : "Instagram, entre na sua conta";
            if (!lateral.Visible)
            {
                var area = Screen.FromControl(this).WorkingArea;
                if (WindowState == FormWindowState.Normal && Width < 1180 * k && area.Width >= 1180 * k) { Width = (int)(1180 * k); if (Right > area.Right) Left = Math.Max(area.Left, area.Right - Width); }
                lateral.Visible = true;
            }
            if (WindowState == FormWindowState.Minimized) WindowState = FormWindowState.Normal;
            Medir();
        }
        else lateral.Visible = false;
    }

    // no login o painel fica largo, senão o Instagram acha que é um tablet e esconde os campos
    void Medir()
    {
        if (!lateral.Visible || WindowState == FormWindowState.Minimized) return;
        int w = (int)(robo ? Math.Min(430 * k, ClientSize.Width * .46) : Math.Min(1000 * k, ClientSize.Width * .72));
        if (lateral.Width != w) lateral.Width = w;
        Zoom();
    }

    void Zoom()
    {
        if (insta == null || insta.CoreWebView2 == null || insta.Width < 50) return;
        double z = Math.Max(.25, insta.Width / (LarguraInsta * (double)k));
        if (Math.Abs(insta.ZoomFactor - z) > .005) insta.ZoomFactor = z;
    }

    // O servidor pede uma coisa por vez: abrir uma página do Instagram, ler, fotografar ou mostrar o painel.
    async void Atender()
    {
        while (!saindo)
        {
            Dictionary<string, object> p = null;
            try { p = ((Dictionary<string, object>)await Task.Run(() => Servidor.Pedir("nav-proximo", null, 35000)))["pedido"] as Dictionary<string, object>; } catch { }
            if (p == null) { await Task.Delay(300); continue; }
            object valor = null; bool ok = true;
            try { valor = await Fazer(p); } catch (Exception x) { ok = false; valor = x.Message; }
            var r = new { id = p["id"], ok = ok, valor = valor };
            for (int i = 0; i < 3; i++) try { await Task.Run(() => Servidor.Pedir("nav-resposta", r, 15000)); break; } catch { }
        }
    }

    async Task<object> Fazer(Dictionary<string, object> p)
    {
        var acao = (string)p["acao"];
        if (acao == "painel")
        {
            bool aberto = (bool)p["aberto"];
            if (aberto) await PrepararInsta();
            Painel(aberto, p.ContainsKey("modo") ? p["modo"] as string : null);
            await Task.Delay(300); Zoom();
            return null;
        }
        await PrepararInsta();
        var c = insta.CoreWebView2;
        if (acao == "ir")
        {
            var u = (string)p["url"];
            if (!u.StartsWith("https://www.instagram.com/")) throw new Exception("endereço não permitido");
            var fim = new TaskCompletionSource<string>();
            EventHandler<CoreWebView2NavigationCompletedEventArgs> pronto = (s, e) => fim.TrySetResult(e.IsSuccess || e.WebErrorStatus == CoreWebView2WebErrorStatus.OperationCanceled ? "" : e.HttpStatusCode == 429 ? "error 429" : e.WebErrorStatus + " " + e.HttpStatusCode);
            c.NavigationCompleted += pronto;
            try
            {
                c.Navigate(u);
                if (await Task.WhenAny(fim.Task, Task.Delay(45000)) != fim.Task) throw new Exception("demorou demais");
                if (fim.Task.Result != "") throw new Exception(fim.Task.Result);
            }
            finally { c.NavigationCompleted -= pronto; }
            await Task.Delay(Math.Min(20000, Convert.ToInt32(p["espera"])));
            return null;
        }
        if (acao == "js") return await c.ExecuteScriptAsync((string)p["codigo"]);
        if (acao == "foto")
        {
            // o painel é pequeno na tela, mas a foto sai em tamanho bom para enxergar a edição
            var m = (Dictionary<string, object>)new JavaScriptSerializer().DeserializeObject(await c.CallDevToolsProtocolMethodAsync("Page.getLayoutMetrics", "{}"));
            var v = (Dictionary<string, object>)m["cssVisualViewport"];
            double w = Convert.ToDouble(v["clientWidth"], CultureInfo.InvariantCulture), h = Convert.ToDouble(v["clientHeight"], CultureInfo.InvariantCulture), z = insta.ZoomFactor;
            // o recorte é medido na tela, não na página: por isso o zoom entra na conta
            w *= z; h *= z;
            var clip = string.Format(CultureInfo.InvariantCulture, "{{\"format\":\"jpeg\",\"quality\":75,\"clip\":{{\"x\":0,\"y\":0,\"width\":{0},\"height\":{1},\"scale\":{2}}}}}", w, Math.Min(h, w * 1.6), Math.Min(3, 1100.0 / Math.Max(100, w * k)));
            var tarefa = c.CallDevToolsProtocolMethodAsync("Page.captureScreenshot", clip);
            if (await Task.WhenAny(tarefa, Task.Delay(15000)) != tarefa) throw new Exception("a foto demorou demais");
            return ((Dictionary<string, object>)new JavaScriptSerializer { MaxJsonLength = int.MaxValue }.DeserializeObject(tarefa.Result))["data"];
        }
        throw new Exception("pedido desconhecido");
    }

    // ---------- avisos ----------
    async Task Olhar()
    {
        Dictionary<string, object> r = null;
        try { r = (Dictionary<string, object>)await Task.Run(() => Servidor.Pedir("fila", null)); } catch { }
        if (r == null) { await Caiu(); return; }
        if (saindo) return;
        ligada = Convert.ToBoolean(r["ligada"]); editando = false; string agora = null;
        foreach (Dictionary<string, object> i in (object[])r["itens"])
        {
            int id = Convert.ToInt32(i["id"]); string s = (string)i["status"], velho, nome = i["nome"] as string ?? "Um vídeo";
            if (nome.Length > 100) nome = nome.Substring(0, 100) + "…";
            if (s == "editando") { editando = true; agora = "Editando " + (nome.Length > 45 ? nome.Substring(0, 45) + "…" : nome); }
            antes.TryGetValue(id, out velho); antes[id] = s;
            if (!conhecida || velho == s) continue;
            if (s == "erro") Avisar("Um vídeo precisa de você", nome, "#fila");
            else if (s == "pronto" && velho == "editando") Avisar("Vídeo pronto", nome, "#prontos");
        }
        var rd = r["rodada"] as Dictionary<string, object>; string sr = rd == null ? "" : (string)rd["status"];
        if (conhecida && rodada == "rodando" && sr != "rodando") Avisar("Prospecção terminada", rd["detalhe"] as string ?? "", "#prospeccao");
        Celular.Ajustar(r.ContainsKey("celular") && Convert.ToBoolean(r["celular"]));
        rodada = sr; conhecida = true;
        pausar.Text = ligada ? "Pausar fila" : "Continuar fila"; pausar.Enabled = true;
        icone.Text = agora ?? (ligada ? Programa.Nome : Programa.Nome + ": fila pausada");
    }

    async Task Caiu()
    {
        if (saindo) return;
        if (servidor != null && !servidor.HasExited) return; // só demorou a responder
        if (servidor != null && servidor.ExitCode == 0) { Fechar(); return; }
        if (await Task.Run(() => Servidor.Vivo())) return;
        quedas.RemoveAll(q => q < DateTime.Now.AddMinutes(-10)); quedas.Add(DateTime.Now);
        if (quedas.Count > 3) { Avisar("O Vulto for Editors parou", "Ele caiu várias vezes seguidas. Abra de novo e, se repetir, veja o arquivo editors.log.", null); await Task.Delay(6000); Fechar(); return; }
        try { await Ligar(); if (tela != null && tela.CoreWebView2 != null) tela.CoreWebView2.Reload(); } catch { }
    }

    void PedirSair()
    {
        if (editando && MessageBox.Show("Um vídeo está sendo editado. Se você sair agora, ele continua de onde parou quando o app abrir de novo.\n\nSair mesmo assim?", Programa.Nome, MessageBoxButtons.YesNo, MessageBoxIcon.Question, MessageBoxDefaultButton.Button2) != DialogResult.Yes) return;
        Fechar();
    }

    async void Fechar()
    {
        if (saindo) return;
        saindo = true; Hide(); icone.Visible = false; Celular.Ajustar(false);
        await Task.Run(() => Servidor.Desligar());
        try { if (servidor != null && !servidor.HasExited) servidor.Kill(); } catch { }
        if (insta != null) insta.Dispose();
        if (tela != null) tela.Dispose();
        icone.Dispose(); Application.Exit();
    }
}
