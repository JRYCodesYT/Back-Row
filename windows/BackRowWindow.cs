using System;
using System.IO;
using System.Drawing;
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
 readonly Button open, reset;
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
  empty = new Panel {Dock=DockStyle.Fill, BackColor=Color.White};
  var vertical=new TableLayoutPanel {ColumnCount=1,RowCount=3,Dock=DockStyle.Fill};
  vertical.RowStyles.Add(new RowStyle(SizeType.Percent,45));
  vertical.RowStyles.Add(new RowStyle(SizeType.AutoSize));
  vertical.RowStyles.Add(new RowStyle(SizeType.Percent,55));
  var box=new FlowLayoutPanel {FlowDirection=FlowDirection.TopDown,Dock=DockStyle.Fill,AutoSize=true,WrapContents=false,Padding=new Padding(34,6,34,12)};
  dropTitle=new Label {Text="Drop your slides here",AutoSize=true,Font=new Font("Segoe UI",21,FontStyle.Regular),Margin=new Padding(0,0,0,6)};
  dropHelp=new Label {Text="PowerPoint, OpenDocument, or PDF",AutoSize=true,ForeColor=Color.FromArgb(63,71,79),Margin=new Padding(0)};
  box.Controls.Add(dropTitle);box.Controls.Add(dropHelp);vertical.Controls.Add(box,0,1);empty.Controls.Add(vertical);
  viewer = new WebView2 { Dock=DockStyle.Fill, Visible=false, AllowExternalDrop=false };
  content.Controls.Add(viewer);content.Controls.Add(empty);
  Controls.Add(content);Controls.Add(toolbar);
  foreach(Control target in new Control[] {this, toolbar, content, empty, vertical, box, dropTitle, dropHelp}) {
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
 async Task InitViewer() {
  open.Enabled=false;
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
   ready=true;open.Enabled=true;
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
  dropHelp.MaximumSize=new Size(Math.Max(320,ClientSize.Width-85),0);
 }
 static string Quote(string p){return "\""+p.Replace("\"","\\\"")+"\"";}
 async void LoadDeck(string path){
  if(!ready||busy)return;
  if(!File.Exists(path)||!IsDeck(path)){
   Fail("Choose a PowerPoint, OpenDocument presentation, or PDF.");return;
  }
  busy=true;open.Enabled=false;reset.Enabled=false;progress.Visible=true;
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
  finally { if(!closed){busy=false;progress.Visible=false;open.Enabled=ready;reset.Enabled=true;progressFile=null;} }
 }
 void Loaded(object sender,CoreWebView2NavigationCompletedEventArgs e) {
  if(!e.IsSuccess){Fail("Couldn't display the results.");return;}
 }
}
