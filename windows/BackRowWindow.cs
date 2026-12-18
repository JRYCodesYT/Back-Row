using System;
using System.IO;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Diagnostics;
using System.Threading.Tasks;
using System.Windows.Forms;
using Microsoft.Web.WebView2.WinForms;
using Microsoft.Web.WebView2.Core;

static class Program {
 [STAThread] static void Main(string[] args) {
  if(args.Length<1)return;
  Application.EnableVisualStyles();
  Application.SetCompatibleTextRenderingDefault(false);
  Application.Run(new BackRow(args));
 }
}
sealed class BackRow : Form {
 static readonly string[] Formats={".pdf",".pptx",".ppt",".pptm",".ppsx",".pps",".ppsm",".potx",".pot",".potm",".odp"}; static bool IsDeck(string path){return Array.IndexOf(Formats,Path.GetExtension(path).ToLowerInvariant())>=0;} readonly string engine, runDir;
 readonly string pythonSource;
 string report, errorFile, progressFile;
 Process worker;
 bool busy = false, closed = false, ready = false;
 readonly Button open, reset, browse;
 readonly Label status, dropTitle, dropHelp;
 readonly Panel empty;
 readonly ProgressBar progress;
 readonly WebView2 viewer;
 readonly Timer timer;
 int scan = 0;
 public BackRow(string[] args) {
  engine = args[0];
  if(args.Length>2 && args[1]=="--source") pythonSource=args[2];
  Text = "Back Row";
  Font = new Font("Segoe UI",9);
  StartPosition = FormStartPosition.CenterScreen;
  Size = new Size(1180,820);
  MinimumSize = new Size(650,510);
  BackColor = Color.White;
  runDir = Path.Combine(Path.GetTempPath(),"BackRow-"+Guid.NewGuid().ToString("N"));
  Directory.CreateDirectory(runDir);
  var toolbar = new FlowLayoutPanel { Dock=DockStyle.Top, Height=46, BackColor=Color.FromArgb(240,242,244), WrapContents=false, Padding=new Padding(9,7,9,5) };
  open = new Button { Text="Open slides...", AutoSize=true, Height=27, Margin=new Padding(0,0,8,0) };
  reset = new Button { Text="Close deck", AutoSize=true, Height=27, Visible=false, Margin=new Padding(0,0,8,0) };
  status = new Label { Text="No deck open", AutoSize=true, Margin=new Padding(2,6,0,0), ForeColor=Color.FromArgb(63,71,79) };
  progress = new ProgressBar { Width=82, Height=14, Visible=false, Style=ProgressBarStyle.Marquee, Margin=new Padding(12,6,0,0) };
  toolbar.Controls.AddRange(new Control[] {open,reset,status,progress});
  var content=new Panel {Dock=DockStyle.Fill};
  empty = new Panel {Dock=DockStyle.Fill, BackColor=Color.FromArgb(252,251,247)};
  var card = new Panel {BackColor=Color.FromArgb(255,254,250), TabStop=false};
  var art = new Panel {Size=new Size(180,103), TabStop=false};
  art.Paint+=DrawSeatMark;
  dropTitle=new Label {Text="Drop your slides here",TextAlign=ContentAlignment.MiddleCenter,
   Font=new Font("Segoe UI",24,FontStyle.Bold),ForeColor=Color.FromArgb(24,35,41)};
  dropHelp=new Label {Text="PowerPoint, OpenDocument, or PDF",TextAlign=ContentAlignment.MiddleCenter,
   ForeColor=Color.FromArgb(68,77,81)};
  browse=new Button {Text="Browse files...",Size=new Size(132,37),FlatStyle=FlatStyle.Flat,
   BackColor=Color.FromArgb(35,55,61),ForeColor=Color.White,UseVisualStyleBackColor=false};
  browse.FlatAppearance.BorderSize=0;
  browse.Click+=delegate { Choose(); };
  var footer=new Label {Text="See your deck from any seat.",TextAlign=ContentAlignment.MiddleCenter,
   ForeColor=Color.FromArgb(68,77,81)};
  card.Paint+=delegate(object sender, PaintEventArgs e) {
   using (var pen=new Pen(Color.FromArgb(143,150,145),1)) {
    pen.DashPattern=new float[] {6,4};
    e.Graphics.DrawRectangle(pen,0,0,card.Width-1,card.Height-1);
   }
  };
  card.Controls.AddRange(new Control[] {art,dropTitle,dropHelp,browse});
  empty.Controls.AddRange(new Control[] {card,footer});
  Action layout=delegate {
   int w=Math.Max(1,Math.Min(660,empty.ClientSize.Width-64));
   int h=Math.Max(1,Math.Min(328,empty.ClientSize.Height-66));
   int top=Math.Max(0,(empty.ClientSize.Height-h-27)/2);
   card.SetBounds((empty.ClientSize.Width-w)/2,top,w,h);
   art.Location=new Point((w-art.Width)/2,Math.Max(6,h/2-133));
   dropTitle.SetBounds(12,h/2-27,Math.Max(0,w-24),52);
   dropHelp.SetBounds(23,h/2+30,Math.Max(0,w-46),48);
   browse.Location=new Point((w-browse.Width)/2,h/2+90);
   footer.SetBounds(card.Left,card.Bottom+8,w,26);
  };
  empty.SizeChanged+=delegate {layout();};
  layout();
  viewer = new WebView2 { Dock=DockStyle.Fill, Visible=false, AllowExternalDrop=false };
  content.Controls.Add(viewer);content.Controls.Add(empty);
  Controls.Add(content);Controls.Add(toolbar);
  foreach(Control target in new Control[] {this, toolbar, content, empty, card, art, dropTitle, dropHelp, browse, footer}) {
   target.AllowDrop=true;target.DragEnter+=DragIn;target.DragDrop+=Dropped;
  }
  open.Click += delegate { Choose(); };
  reset.Click += delegate { ToHome("No deck open"); };
  timer=new Timer {Interval=300};
  timer.Tick+=delegate {if(busy && progressFile!=null)try{if(File.Exists(progressFile)){string stage=File.ReadAllText(progressFile).Trim();if(stage.StartsWith("Checking slide ")||stage=="Preparing slides...")status.Text=stage;}}catch(IOException){}};
  timer.Start();
  Shown+=async delegate{
   await InitViewer();
  };
  FormClosing+=delegate {closed=true; if(worker!=null)try{if(!worker.HasExited)worker.Kill();}catch(InvalidOperationException){} };
  FormClosed+=delegate {
   timer.Stop();
   viewer.Dispose();
   foreach(string f in Directory.GetFiles(runDir))try{File.Delete(f);}catch(IOException){}catch(UnauthorizedAccessException){}
   try{Directory.Delete(runDir);}catch(IOException){}catch(UnauthorizedAccessException){}
  };
 }
 static void DrawSeatMark(object sender, PaintEventArgs e) {
  var g=e.Graphics;
  g.SmoothingMode=SmoothingMode.AntiAlias;
  using(var ink=new Pen(Color.FromArgb(38,55,59),2.3f))
  using(var paper=new SolidBrush(Color.FromArgb(232,238,228)))
  using(var face=new SolidBrush(Color.FromArgb(253,248,229))) {
   ink.LineJoin=LineJoin.Round;
   var screen=new[] {new Point(35,15),new Point(144,13),new Point(146,64),new Point(34,62)};
   g.FillPolygon(paper,screen);
   g.DrawPolygon(ink,screen);
   g.DrawLine(ink,53,31,100,30);
   g.DrawLine(ink,54,43,127,44);
   g.DrawLine(ink,54,51,111,50);
   foreach(int x in new[] {58,90,122}) {
    g.FillEllipse(face,x-8,72,16,16);
    g.DrawEllipse(ink,x-8,72,16,16);
    g.DrawArc(ink,x-12,88,24,15,182,174);
   }
   g.DrawLine(ink,151,19,159,13);
   g.DrawLine(ink,151,27,164,27);
  }
 }
 async Task InitViewer() {
  open.Enabled=browse.Enabled=false;
  try {
   string data=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"Back Row","WebView");
   var env=await CoreWebView2Environment.CreateAsync(null,data);
   await viewer.EnsureCoreWebView2Async(env);
   viewer.CoreWebView2.Settings.AreDevToolsEnabled=false;
   viewer.CoreWebView2.Settings.IsStatusBarEnabled=false;
   viewer.CoreWebView2.Settings.AreHostObjectsAllowed=false;
   viewer.CoreWebView2.Settings.IsWebMessageEnabled=false;
   // The preview displays generated slides, never sign-in forms or web content.
   viewer.CoreWebView2.Settings.IsPasswordAutosaveEnabled=false;
   viewer.CoreWebView2.Settings.IsGeneralAutofillEnabled=false;
   viewer.CoreWebView2.PermissionRequested+=delegate(object sender,CoreWebView2PermissionRequestedEventArgs e){
    e.State=CoreWebView2PermissionState.Deny;
   };
   viewer.CoreWebView2.NavigationStarting+=delegate(object sender,CoreWebView2NavigationStartingEventArgs e){
    if(e.Uri!="about:blank" && (report==null || e.Uri!=new Uri(report).AbsoluteUri))e.Cancel=true;
   };
   viewer.CoreWebView2.NewWindowRequested+=delegate(object sender,CoreWebView2NewWindowRequestedEventArgs e){e.Handled=true;};
   viewer.CoreWebView2.DownloadStarting+=delegate(object sender,CoreWebView2DownloadStartingEventArgs e){e.Cancel=true;};
   viewer.NavigationCompleted+=Loaded;
   ready=true;open.Enabled=browse.Enabled=true;
  } catch(Exception ex) { Fail("The Windows preview couldn't start. Check that Microsoft Edge WebView2 Runtime is installed. "+ex.Message); }
 }
 void Choose(){
  if(!ready||busy)return;
  using(var dialog=new OpenFileDialog { Filter="Slide decks|*.pdf;*.pptx;*.ppt;*.pptm;*.ppsx;*.pps;*.ppsm;*.potx;*.pot;*.potm;*.odp|PowerPoint|*.pptx;*.ppt;*.pptm;*.ppsx;*.pps;*.ppsm;*.potx;*.pot;*.potm|PDF|*.pdf|OpenDocument|*.odp", CheckFileExists=true, Multiselect=false, Title="Open slides" })
   if(dialog.ShowDialog(this)==DialogResult.OK)LoadDeck(dialog.FileName);
 }
 void DragIn(object o, DragEventArgs e){
  if(ready&&!busy&&e.Data.GetDataPresent(DataFormats.FileDrop)) {
   var paths=e.Data.GetData(DataFormats.FileDrop) as string[];
   if(paths!=null&&paths.Length==1&&IsDeck(paths[0]))e.Effect=DragDropEffects.Copy;
  }
 }
 void Dropped(object o, DragEventArgs e){
  if(!ready||busy||!e.Data.GetDataPresent(DataFormats.FileDrop))return;
  var paths=e.Data.GetData(DataFormats.FileDrop) as string[];
  if(paths!=null&&paths.Length==1)LoadDeck(paths[0]);
  else status.Text="Drop one slide deck at a time.";
 }
 void ToHome(string message){
  viewer.Visible=false;empty.Visible=true;empty.BringToFront();reset.Visible=false;
  status.Text=message;dropTitle.Text="Drop your slides here";dropHelp.Text="PowerPoint, OpenDocument, or PDF";
 }
 void Fail(string message){
  ToHome("Could not open the deck");
  dropHelp.Text=message;
 }
 static string Quote(string p){return "\""+p.Replace("\"","\\\"")+"\"";}
 async void LoadDeck(string path){
  if(!ready||busy)return;
  if(!File.Exists(path)||!IsDeck(path)){
   Fail("Choose a PowerPoint, OpenDocument presentation, or PDF.");return;
  }
  busy=true;open.Enabled=browse.Enabled=false;reset.Enabled=false;progress.Visible=true;
  status.Text="Opening "+Path.GetFileName(path)+"...";
  string baseName=Path.Combine(runDir,"report-"+(++scan).ToString());
  string outfile=baseName+".html";
  errorFile=baseName+".status";
  progressFile=errorFile;
  try {
   var info=new ProcessStartInfo {
    FileName=engine,UseShellExecute=false,CreateNoWindow=true,
    Arguments=(pythonSource!=null?Quote(pythonSource)+" ":"")+Quote(path)+" --out "+Quote(outfile)+" --status-file "+Quote(errorFile)
   };
   worker=Process.Start(info);
   int code=await Task.Run(delegate{worker.WaitForExit();return worker.ExitCode;});
   worker.Dispose();worker=null;
   if(closed)return;
   if(code!=0||!File.Exists(outfile)){
    string msg=File.Exists(errorFile)?File.ReadAllText(errorFile).Trim():"";
    if(msg.StartsWith("Error: ")) msg=msg.Substring(7);
    else msg="Couldn't open this PDF. Try exporting it again.";
    Fail(msg);return;
   }
   report=outfile;
   viewer.Visible=true;empty.Visible=false;viewer.BringToFront();
   viewer.Source=new Uri(outfile);
   reset.Visible=true;status.Text=Path.GetFileName(path);
  } catch(Exception) { if(!closed)Fail("Couldn't open the deck. Try exporting a fresh copy."); }
  finally { if(!closed){busy=false;progress.Visible=false;open.Enabled=browse.Enabled=ready;reset.Enabled=true;progressFile=null;} }
 }
 void Loaded(object sender,CoreWebView2NavigationCompletedEventArgs e) {
  if(!e.IsSuccess){Fail("Couldn't display the results.");return;}
 }
}
