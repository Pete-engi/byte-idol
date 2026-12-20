using System;
using System.IO;
using System.Text;
using System.Linq;
using System.Diagnostics;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Markup;
using System.Windows.Threading;
using Microsoft.Win32;
class SongLab {
 static readonly string home=AppDomain.CurrentDomain.BaseDirectory;
 static readonly string data=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"SongLabCommunity");
 static readonly string songs=Path.Combine(data,"Songs");
 static readonly string[] names={"Reed - Country","Kai - Rap","Ivy - UK pop","Miles - UK soul","June - US pop","Luz - Latin pop"};
 static readonly string uv=Path.Combine(home,@"tools\bin\uv.exe");
 static readonly string py=Path.Combine(home,@"runtime\cpython-3.11.18-windows-x86_64-none\python.exe");
 Window w; MediaPlayer player=new MediaPlayer(); string selected,folder,working,log;
 bool playing,updating,busy;
 T Get<T>(string id) where T:class {return w.FindName(id) as T;}
 Button B(string id){return Get<Button>(id);}
 TextBlock T(string id){return Get<TextBlock>(id);}
 ListBox list{get{return Get<ListBox>("Library");}}
 Slider seek{get{return Get<Slider>("Seek");}}
 static Brush Ink(string s){return (Brush)new BrushConverter().ConvertFromString(s);}
 static string Read(string file){try{return File.ReadAllText(file).Trim();}catch{return "";}}
 static string Q(string s){return "\""+s+"\"";}
 static string Clock(double t){return TimeSpan.FromSeconds(t).ToString(@"m\:ss");}
 static string Short(string s,int n){s=s.Replace("\r"," ").Replace("\n"," ");return s.Length>n?s.Substring(0,n)+"…":s;}
 void Status(string s){w.Dispatcher.Invoke(()=>{T("Status").Text=s;});}
 void SetVoice(string s){
  selected=s;File.WriteAllText(Path.Combine(data,"voice.txt"),s);
  foreach(Button b in Get<Panel>("Voices").Children){
   bool on=(string)b.Tag==s;
   b.Background=Ink(on?"#A5EDC6":"#242D32");b.Foreground=Ink(on?"#152621":"#E7ECEA");
  }
 }
 void LoadSongs(string choose){
  list.Items.Clear();
  foreach(var d in Directory.GetDirectories(songs).OrderByDescending(p=>Directory.GetLastWriteTime(p))){
   if(!File.Exists(Path.Combine(d,"complete")))continue;
   string v=Read(Path.Combine(d,"voice.txt")).Split(' ')[0];
   var item=new ListBoxItem{Tag=d,ToolTip=Read(Path.Combine(d,"prompt.txt"))};
   var lines=new StackPanel();
   lines.Children.Add(new TextBlock{Text=Short((string)item.ToolTip,38),TextWrapping=TextWrapping.Wrap,Width=177,FontWeight=FontWeights.SemiBold});
   lines.Children.Add(new TextBlock{Text=v+"   ·   "+File.GetLastWriteTime(Path.Combine(d,"complete")).ToString("MMM d, HH:mm"),FontSize=12,Margin=new Thickness(0,5,0,0),Foreground=Ink("#B1D1C5")});
   item.Content=lines;list.Items.Add(item);if(d==choose)list.SelectedItem=item;
  }
  T("Empty").Visibility=list.Items.Count==0?Visibility.Visible:Visibility.Collapsed;
  if(list.SelectedIndex<0&&list.Items.Count>0)list.SelectedIndex=0;
 }
 void Toggle(bool go){playing=go;if(go)player.Play();else player.Pause();B("Play").Content=go?"Ⅱ":"▶";}
 void Listen(string path,string title,string dir,bool autoplay){
  Toggle(false);player.Close();folder=dir;
  B("Wav").IsEnabled=B("Mp3").IsEnabled=dir!=null;
  B("Lyrics").IsEnabled=dir!=null&&File.Exists(Path.Combine(dir,"lyrics.txt"));
  T("Title").Text=title;B("Play").IsEnabled=true;
  updating=true;seek.Value=0;updating=false;
  player.Open(new Uri(path));if(autoplay)Toggle(true);
 }
 void Save(string ext){
  if(folder==null)return;
  var dialog=new SaveFileDialog{Filter=ext.ToUpper()+" audio|*."+ext,FileName="Song Lab - "+Read(Path.Combine(folder,"voice.txt")).Split(' ')[0]+"."+ext,DefaultExt="."+ext};
  if(dialog.ShowDialog(w)==true)try{File.Copy(Path.Combine(folder,"song."+ext),dialog.FileName,true);Status("Saved "+dialog.FileName);}catch(Exception e){MessageBox.Show(w,e.Message);}
 }
 void Run(string exe,string args){
  var start=new ProcessStartInfo(exe,args){WorkingDirectory=home,UseShellExecute=false,CreateNoWindow=true,RedirectStandardOutput=true,RedirectStandardError=true};
  start.EnvironmentVariables["PYTHONUTF8"]="1";start.EnvironmentVariables["PYTHONNOUSERSITE"]="1";
  start.EnvironmentVariables["UV_NO_CONFIG"]="1";start.EnvironmentVariables["UV_HTTP_TIMEOUT"]="300";
  foreach(string key in start.EnvironmentVariables.Keys.Cast<string>().ToArray()){
   if(new[]{"OPENAI_","GITHUB_","GH_","HF_","HUGGING_FACE_","AWS_","PIP_","AZURE_"}.Any(prefix=>key.StartsWith(prefix,StringComparison.OrdinalIgnoreCase)))start.EnvironmentVariables.Remove(key);
  }
  start.EnvironmentVariables["HF_HUB_DISABLE_IMPLICIT_TOKEN"]="1";
  start.EnvironmentVariables["HF_HUB_DISABLE_TELEMETRY"]="1";
  start.EnvironmentVariables.Remove("PYTHONPATH");start.EnvironmentVariables.Remove("PYTHONHOME");
  using(var p=new Process{StartInfo=start})using(var f=new StreamWriter(log,true)){
   f.AutoFlush=true;
   DataReceivedEventHandler output=(o,e)=>{if(e.Data!=null)lock(f){f.WriteLine(e.Data);}};
   p.OutputDataReceived+=output;p.ErrorDataReceived+=output;
   p.Start();p.BeginOutputReadLine();p.BeginErrorReadLine();p.WaitForExit();
   if(p.ExitCode!=0)throw new Exception("Could not complete this step. Check "+log);
  }
 }
 bool Ready(){return File.Exists(py)&&File.Exists(Path.Combine(home,"installed.ok"));}
 void Setup(){
  string pip="pip install --no-cache --break-system-packages --python "+Q(py)+" ";
  Status("Setting up the local runtime…");
  Run(uv,"python install 3.11.18 --install-dir runtime --no-bin");
  Status("Installing NVIDIA audio support…");
  Run(uv,pip+"--index https://download.pytorch.org/whl/cu128 torch==2.10.0+cu128 torchaudio==2.10.0+cu128");
  Run(py,"-c \"import torch,sys;sys.exit(0 if torch.cuda.is_available() and torch.cuda.is_bf16_supported() else 1)\"");
  Status("Installing the music and singing tools…");
  Run(uv,pip+@"-r engine\locked.txt");
  if(File.Exists(Path.Combine(home,@"engine\Singing\SoulX-Singer-main\cli\inference.py")))
   Run(uv,pip+@"--target engine\Singing\lib --no-deps transformers==4.41.2 tokenizers==0.19.1 huggingface_hub==0.36.0");
  Status("Downloading music and voice models. This may take a while…");
  Run(py,@"-u engine\setup.py");
  File.WriteAllText(Path.Combine(home,"installed.ok"),"1");
 }
 async void Create(){
  string prompt=Get<TextBox>("Prompt").Text.Trim();
  if(prompt.Length==0){Status("Enter a song idea first.");Get<TextBox>("Prompt").Focus();return;}
  if(!Ready()&&MessageBox.Show(w,"First use downloads the local music engine and models. Allow 25 GB free space and a compatible NVIDIA GPU. Continue?","Song Lab setup",MessageBoxButton.YesNo)!=MessageBoxResult.Yes)return;
  busy=true;B("Create").IsEnabled=false;B("Create").Content="Making your song…";Get<ProgressBar>("Progress").Visibility=Visibility.Visible;
  try{
   string dir=Path.Combine(songs,DateTime.Now.ToString("yyyyMMdd-HHmmss-fff"));
   Directory.CreateDirectory(dir);working=dir;log=Path.Combine(dir,"render.log");
   File.WriteAllText(Path.Combine(dir,"voice.txt"),Get<CheckBox>("Instrumental").IsChecked==true?"Instrumental":selected);
   File.WriteAllText(Path.Combine(dir,"prompt.txt"),prompt);
   File.WriteAllText(Path.Combine(dir,"seconds.txt"),new int[]{45,120,180,240}[Get<ComboBox>("Length").SelectedIndex].ToString());
   Status("Starting…");
   await Task.Run(()=>{if(!Ready())Setup();Run(py,@"-u engine\create.py "+Q(dir));});
   if(!File.Exists(Path.Combine(dir,"complete")))throw new Exception("No completed audio. See "+log);
   LoadSongs(dir);Status(File.Exists(Path.Combine(dir,"guide.txt"))?Read(Path.Combine(dir,"guide.txt")):"Song ready. Press play or save a copy.");
  }catch(Exception e){Status(e.Message);MessageBox.Show(w,e.Message,"Song Lab");}
  finally{working=null;busy=false;B("Create").Content="Create song";B("Create").IsEnabled=true;Get<ProgressBar>("Progress").Visibility=Visibility.Collapsed;}
 }
 void Init(){
  Directory.CreateDirectory(songs);
  using(var f=File.OpenRead(Path.Combine(home,"Window.xaml")))w=(Window)XamlReader.Load(f);
  foreach(string name in names){
   var b=new Button{Tag=name,Margin=new Thickness(4),Padding=new Thickness(12,8,12,8)};
   string[] parts=name.Split(new string[]{" - "},StringSplitOptions.None);
   var stack=new StackPanel();stack.Children.Add(new TextBlock{Text=parts[0],FontSize=17,FontWeight=FontWeights.SemiBold,HorizontalAlignment=HorizontalAlignment.Center});
   stack.Children.Add(new TextBlock{Text=parts[1],FontSize=12,HorizontalAlignment=HorizontalAlignment.Center});
   b.Content=stack;b.Click+=(o,e)=>{SetVoice(name);Get<CheckBox>("Instrumental").IsChecked=false;};Get<Panel>("Voices").Children.Add(b);
  }
  string old=Read(Path.Combine(data,"voice.txt"));SetVoice(names.Contains(old)?old:names[0]);
  Get<TextBox>("Prompt").TextChanged+=(o,e)=>T("Hint").Visibility=Get<TextBox>("Prompt").Text.Length==0?Visibility.Visible:Visibility.Collapsed;
  B("Play").IsEnabled=B("Mp3").IsEnabled=B("Wav").IsEnabled=B("Lyrics").IsEnabled=false;
  B("Preview").IsEnabled=names.All(n=>File.Exists(Path.Combine(home,"engine","previews",n+".wav")));
  B("Preview").Click+=(o,e)=>{list.UnselectAll();Listen(Path.Combine(home,"engine","previews",selected+".wav"),selected+"   /   Preview",null,true);};
  list.SelectionChanged+=(o,e)=>{var it=list.SelectedItem as ListBoxItem;if(it==null)return;string d=(string)it.Tag;Listen(Path.Combine(d,"song.wav"),Read(Path.Combine(d,"voice.txt")).Split(' ')[0]+"   /   "+Short((string)it.ToolTip,60),d,false);};
  B("Play").Click+=(o,e)=>Toggle(!playing);B("Wav").Click+=(o,e)=>Save("wav");B("Mp3").Click+=(o,e)=>Save("mp3");
  B("Folder").Click+=(o,e)=>Process.Start("explorer.exe",Q(songs));
  B("Lyrics").Click+=(o,e)=>new Window{Owner=w,Title="Lyrics",Width=490,Height=580,WindowStartupLocation=WindowStartupLocation.CenterOwner,Content=new TextBox{Text=Read(Path.Combine(folder,"lyrics.txt")),IsReadOnly=true,TextWrapping=TextWrapping.Wrap,VerticalScrollBarVisibility=ScrollBarVisibility.Auto,Padding=new Thickness(24),FontSize=17}}.ShowDialog();
  player.MediaEnded+=(o,e)=>{Toggle(false);player.Position=TimeSpan.Zero;};
  player.MediaFailed+=(o,e)=>{Toggle(false);Status("Playback failed. "+e.ErrorException.Message);};
  seek.ValueChanged+=(o,e)=>{if(!updating&&player.NaturalDuration.HasTimeSpan)player.Position=TimeSpan.FromSeconds(seek.Value);};
  var tick=new DispatcherTimer{Interval=TimeSpan.FromMilliseconds(300)};
  tick.Tick+=(o,e)=>{
    if(working!=null){string note=Read(Path.Combine(working,"progress.txt"));if(note!="")Status(note);}
    if(player.NaturalDuration.HasTimeSpan){
     updating=true;seek.Maximum=player.NaturalDuration.TimeSpan.TotalSeconds;seek.Value=player.Position.TotalSeconds;updating=false;
     T("Time").Text=Clock(seek.Value)+" / "+Clock(seek.Maximum);
    }
  };tick.Start();
  B("Create").Click+=(o,e)=>Create();LoadSongs(null);
  Status(Ready()?"Your songs stay on this computer.":"The first song requires a one-time download and a compatible NVIDIA GPU.");
  w.Closing+=(o,e)=>{if(busy&&MessageBox.Show(w,"Song creation is still running. Close the window and let it finish in the background?","Song Lab",MessageBoxButton.YesNo)!=MessageBoxResult.Yes)e.Cancel=true;};
 }
 [STAThread] static int Main(string[] args){
  try{var app=new Application();var lab=new SongLab();lab.Init();
   if(args.Contains("--check")){lab.w.Measure(new Size(990,740));return 0;}
   if(args.Contains("--player-test")){
    var timeout=new DispatcherTimer{Interval=TimeSpan.FromSeconds(15)};
    timeout.Tick+=(o,e)=>app.Shutdown(3);timeout.Start();
    lab.player.IsMuted=true;
    lab.player.MediaOpened+=(o,e)=>{lab.Toggle(true);};
    var check=new DispatcherTimer{Interval=TimeSpan.FromMilliseconds(250)};
    check.Tick+=(o,e)=>{if(lab.player.Position.TotalSeconds>.4)app.Shutdown(0);};check.Start();
    if(args.Length!=2||!File.Exists(args[1]))return 2;
    lab.player.Open(new Uri(Path.GetFullPath(args[1])));
    return app.Run();
   }
   return app.Run(lab.w);
  }catch(Exception ex){if(args.Contains("--check"))File.WriteAllText(Path.Combine(home,"check.log"),ex.ToString());else MessageBox.Show(ex.Message,"Song Lab");return 1;}
 }
}
