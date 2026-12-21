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
class ByteIdol {
 static readonly string home=AppDomain.CurrentDomain.BaseDirectory;
 static readonly string data=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"ByteIdol");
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
   b.Background=Ink(on?"#392F52":"#23212F");b.Foreground=Ink("#F7F4FF");
   b.BorderBrush=Ink(on?"#C2A0FF":"#343140");
   ((TextBlock)((Grid)b.Content).Children[2]).Text=on?"✓":"";
  }
 }
 string Group(string dir){
  string id=Read(Path.Combine(dir,"group.txt"));
  return id.Length==0?Path.GetFileName(dir):id;
 }
 string[] Family(string dir){
  if(dir==null)return new string[0];
  string id=Group(dir);
  return Directory.GetDirectories(songs).Where(x=>File.Exists(Path.Combine(x,"complete"))&&Group(x)==id).OrderBy(x=>x).ToArray();
 }
 TimeSpan? resumeAt;
 bool music;
 string part="";
 void Page(bool library){
  music=library;
  Get<FrameworkElement>("Compose").Visibility=library?Visibility.Collapsed:Visibility.Visible;
  Get<FrameworkElement>("ListenPage").Visibility=library?Visibility.Visible:Visibility.Collapsed;
  foreach(string key in new[]{"Music","NewSong"}){
   bool on=(key=="Music")==library;
   B(key).Background=Ink(on?"#433653":"#171522");
   B(key).Foreground=Ink(on?"#F4E9FF":"#C6C0D8");
  }
  if(library&&folder==null&&list.Items.Count>0)list.SelectedIndex=0;
  if(!library&&folder!=null)Toggle(false);
  if(!busy)Status(library?"Choose a song to play or save.":"Type an idea or try an example. You can keep the defaults.");
  Controls();
 }
 void Controls(){
  bool ok=folder!=null&&!busy;
  B("Winner").IsEnabled=B("Extend").IsEnabled=B("Redo").IsEnabled=ok;
  B("Compare").IsEnabled=ok&&Family(folder).Length>1;
  bool silent=Get<CheckBox>("Instrumental").IsChecked==true;
  B("Create").IsEnabled=!busy;
  B("Preview").IsEnabled=!busy&&!silent;
  B("Preview").Content="▷   Hear "+selected.Split(' ')[0];
  Get<Panel>("Voices").Opacity=silent ? .42 : 1;
  Get<FrameworkElement>("Details").Visibility=folder!=null?Visibility.Visible:Visibility.Collapsed;
  Get<FrameworkElement>("Player").Visibility=(music&&folder!=null||!music&&folder==null&&B("Play").IsEnabled)?Visibility.Visible:Visibility.Collapsed;
  if(folder!=null){
   string[] versions=Family(folder);
   T("SongName").Text=NameOf(folder);
   T("Track").Text=Read(Path.Combine(folder,"prompt.txt"));
   string review=Read(Path.Combine(folder,"review.txt"));
   T("Review").Text=review;
   T("Review").Visibility=review.Length>0?Visibility.Visible:Visibility.Collapsed;
   T("Info").Text=Read(Path.Combine(folder,"voice.txt"))+"   ·   "+Read(Path.Combine(folder,"seconds.txt"))+" seconds   ·   Version "+(Array.IndexOf(versions,folder)+1)+" of "+versions.Length;
   B("Compare").Content="Play version "+((Array.IndexOf(versions,folder)+1)%Math.Max(versions.Length,1)+1);
   B("Redo").Content=Read(Path.Combine(folder,"voice.txt"))=="Instrumental"?"Generate another instrumental":"Generate again with new lyrics";
   B("Compare").Visibility=versions.Length>1?Visibility.Visible:Visibility.Collapsed;
   B("Winner").Content=File.Exists(Path.Combine(folder,"best"))?"★ Favorite":"☆ Pick favorite";
  }
 }
 string NameOf(string d){
  string text=Read(Path.Combine(d,"prompt.txt")).Split(new[]{'.','!','?',',','\n'})[0];
  int start=text.IndexOf(" about ",StringComparison.OrdinalIgnoreCase);
  if(start>=0)text=text.Substring(start+7).Trim();
  return text.Length==0?"Untitled":Short(char.ToUpperInvariant(text[0])+text.Substring(1),44);
 }
 string Subtitle(string d){
  return (File.Exists(Path.Combine(d,"best"))?"★  ":"")+Read(Path.Combine(d,"voice.txt")).Split(' ')[0]+"  ·  "+Read(Path.Combine(d,"label.txt"))+"  ·  "+File.GetLastWriteTime(Path.Combine(d,"complete")).ToString("MMM d, HH:mm");
 }
 void LoadSongs(string choose){
  list.Items.Clear();
  foreach(var d in Directory.GetDirectories(songs).OrderByDescending(p=>File.GetLastWriteTime(Path.Combine(p,"complete")))){
   if(!File.Exists(Path.Combine(d,"complete")))continue;
   if(choose==null)choose=Family(d).FirstOrDefault(x=>File.Exists(Path.Combine(x,"best")))??d;
   var item=new ListBoxItem{Tag=d,ToolTip=Read(Path.Combine(d,"prompt.txt"))};
   var lines=new StackPanel();
   lines.Children.Add(new TextBlock{Text=NameOf(d),TextWrapping=TextWrapping.Wrap,Width=216,FontWeight=FontWeights.SemiBold});
   lines.Children.Add(new TextBlock{Text=Subtitle(d),FontSize=12,Margin=new Thickness(0,5,0,0),Foreground=Ink("#CBBCE2")});
   item.Content=lines;list.Items.Add(item);if(d==choose)list.SelectedItem=item;
  }
  Get<FrameworkElement>("Empty").Visibility=list.Items.Count==0?Visibility.Visible:Visibility.Collapsed;
  if(list.SelectedIndex<0&&list.Items.Count>0)list.SelectedIndex=0;
 }
 void Toggle(bool go){playing=go;if(go)player.Play();else player.Pause();B("Play").Content=go?"Ⅱ  Pause":"▶  Play";}
 void Listen(string path,string title,string dir,bool autoplay){
  Toggle(false);player.Close();folder=dir;
  B("Wav").IsEnabled=B("Mp3").IsEnabled=dir!=null;
  B("Lyrics").IsEnabled=dir!=null&&File.Exists(Path.Combine(dir,"lyrics.txt"));
  T("Title").Text=title;B("Play").IsEnabled=true;
  updating=true;seek.Value=0;updating=false;
  T("Time").Text="";Controls();player.Open(new Uri(path));if(autoplay)Toggle(true);
 }
 void Save(string ext){
  if(folder==null)return;
  string name=NameOf(folder);
  foreach(char bad in Path.GetInvalidFileNameChars())name=name.Replace(bad,'-');
  string suffix=Path.GetFileName(folder);
  string version=" - V"+(Array.IndexOf(Family(folder),folder)+1)+" - "+suffix.Substring(Math.Max(0,suffix.Length-6));
  var dialog=new SaveFileDialog{Filter=ext.ToUpper()+" audio|*."+ext,FileName=name+version+"."+ext,DefaultExt="."+ext};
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
 async void Create(string mode){
  if(busy)return;
  bool preview=mode=="preview", encore=mode=="extend"||mode=="regenerate";
  string source=folder;
  if(encore&&source==null)return;
  string voice=encore?Read(Path.Combine(source,"voice.txt")):
   (!preview&&Get<CheckBox>("Instrumental").IsChecked==true?"Instrumental":selected);
  string prompt=preview?"A catchy upbeat pop chorus, vocal starts immediately, clear lead and acoustic guitar":
   encore?Read(Path.Combine(source,"prompt.txt")):Get<TextBox>("Prompt").Text.Trim();
  if(prompt.Length==0){Status("Describe your song first.");Get<TextBox>("Prompt").Focus();return;}
  string seconds=encore?Read(Path.Combine(source,"seconds.txt")):
   new int[]{45,120,180,240}[Get<ListBox>("Length").SelectedIndex].ToString();
  int count=mode=="new"?Get<ListBox>("Takes").SelectedIndex+1:1;
  string cache=Path.Combine(data,"Auditions",voice);
  if(preview&&File.Exists(Path.Combine(cache,"complete"))&&File.Exists(Path.Combine(cache,"song.wav"))){
   list.UnselectAll();Listen(Path.Combine(cache,"song.wav"),voice+"   /   Audition",null,true);return;
  }
  if(!Ready()&&MessageBox.Show(w,"First use downloads models and tools. Allow 25 GB free space and a compatible NVIDIA GPU. Continue?","Byte Idol setup",MessageBoxButton.YesNo)!=MessageBoxResult.Yes)return;
  busy=true;Get<FrameworkElement>("Compose").IsEnabled=false;Toggle(false);Controls();Get<ProgressBar>("Progress").Visibility=Visibility.Visible;
  B("Create").Content=preview?"Making a voice sample…":"Making music…";
  string first=null,group=mode=="regenerate"?Group(source):Guid.NewGuid().ToString("N");
  try{
   for(int i=0;i<count;i++){
    part=count>1?"Version "+(i+1)+" of "+count+"  ·  ":"";
    string action=i==0?mode:"take";
    string dir=preview?cache:Path.Combine(songs,DateTime.Now.ToString("yyyyMMdd-HHmmss-fff")+"-"+Guid.NewGuid().ToString("N").Substring(0,6));
    Directory.CreateDirectory(dir);working=dir;log=Path.Combine(dir,"render.log");
    File.WriteAllText(Path.Combine(dir,"action.txt"),action);
    File.WriteAllText(Path.Combine(dir,"group.txt"),group);
    File.WriteAllText(Path.Combine(dir,"label.txt"),mode=="extend"?"+30s":mode=="regenerate"?"New":"V"+(i+1));
    if(encore||i>0)File.WriteAllText(Path.Combine(dir,"source.txt"),Path.GetFileName(i>0?first:source));
    File.WriteAllText(Path.Combine(dir,"voice.txt"),voice);
    File.WriteAllText(Path.Combine(dir,"prompt.txt"),prompt);
    File.WriteAllText(Path.Combine(dir,"seconds.txt"),seconds);
    Status("Starting…");
    await Task.Run(()=>{if(!Ready())Setup();Run(py,@"-u engine\create.py "+Q(dir));});
    if(!File.Exists(Path.Combine(dir,"complete")))throw new Exception("No completed audio. See "+log);
    if(first==null)first=dir;
    if(!preview)LoadSongs(first);
   }
   if(preview){Page(false);list.UnselectAll();Listen(Path.Combine(cache,"song.wav"),voice+"   /   Audition",null,true);Status("Style preview · Performances vary with each song.");}
   else {Page(true);Status(count>1?"Press Play, then switch versions to compare.":"Your song is ready. Press Play to listen.");}
  }catch(Exception e){Status(e.Message);MessageBox.Show(w,e.Message,"Byte Idol");}
  finally{working=null;busy=false;Get<FrameworkElement>("Compose").IsEnabled=true;part="";UpdateCreate();Controls();Get<ProgressBar>("Progress").Visibility=Visibility.Collapsed;}
 }
 void UpdateCreate(){
  int count=Get<ListBox>("Takes").SelectedIndex+1;
  B("Create").Content=count>1?"Create "+count+" versions":"Create song";
 }
 void Init(){
  Directory.CreateDirectory(songs);
  using(var f=File.OpenRead(Path.Combine(home,"Window.xaml")))w=(Window)XamlReader.Load(f);
  foreach(string name in names){
   var b=new Button{Tag=name,Margin=new Thickness(4),Padding=new Thickness(12,8,12,8)};
   string[] parts=name.Split(new string[]{" - "},StringSplitOptions.None);
   int index=Array.IndexOf(names,name);
   string[] colors={"#FFC493","#8EDDE5","#E9ACE1","#B3BDFF","#FFE395","#FFABAD"};
   b.BorderThickness=new Thickness(1);b.Padding=new Thickness(0,9,0,9);
   b.HorizontalContentAlignment=HorizontalAlignment.Stretch;
   System.Windows.Automation.AutomationProperties.SetName(b,name);
   var row=new Grid{Margin=new Thickness(13,0,12,0)};
   var mark=new Border{Width=36,Height=36,Background=Ink(colors[index]),CornerRadius=new CornerRadius(18),HorizontalAlignment=HorizontalAlignment.Left};
   var bars=new StackPanel{Orientation=Orientation.Horizontal,HorizontalAlignment=HorizontalAlignment.Center,VerticalAlignment=VerticalAlignment.Center};
   int[][] levels={new[]{7,13,20,12,6},new[]{10,19,8,15,6},new[]{5,11,18,14,9},new[]{12,7,17,9,8},new[]{6,17,11,18,6},new[]{9,13,7,20,8}};
   foreach(int h in levels[index])bars.Children.Add(new Border{Width=2.5,Height=h,CornerRadius=new CornerRadius(2),Margin=new Thickness(1,0,1,0),Background=Ink("#292238")});
   mark.Child=bars;row.Children.Add(mark);
   var stack=new StackPanel{Margin=new Thickness(49,0,20,0)};stack.Children.Add(new TextBlock{Text=parts[0],FontSize=16,FontWeight=FontWeights.SemiBold});
   stack.Children.Add(new TextBlock{Text=parts[1],FontSize=13,Foreground=Ink("#C2BDCF")});
   row.Children.Add(stack);row.Children.Add(new TextBlock{FontSize=18,Foreground=Ink("#C5ABFF"),VerticalAlignment=VerticalAlignment.Center,HorizontalAlignment=HorizontalAlignment.Right});
   b.Content=row;b.Click+=(o,e)=>{SetVoice(name);Get<CheckBox>("Instrumental").IsChecked=false;Controls();};Get<Panel>("Voices").Children.Add(b);
  }
  string old=Read(Path.Combine(data,"voice.txt"));SetVoice(names.Contains(old)?old:names[0]);
  B("Play").IsEnabled=B("Mp3").IsEnabled=B("Wav").IsEnabled=B("Lyrics").IsEnabled=false;
  Get<CheckBox>("Instrumental").Click+=(o,e)=>Controls();
  B("NewSong").Click+=(o,e)=>Page(false);B("First").Click+=(o,e)=>Page(false);
  B("Music").Click+=(o,e)=>Page(true);
  string[] examples={"A sunny pop song about a road trip with my best friends. Add handclaps and a catchy chorus.","A quiet country ballad about saying goodbye to my hometown, with soft acoustic guitar.","A bouncy rap about learning to skateboard and finally landing my first trick."};
  int example=0;
  var promptBox=Get<TextBox>("Prompt");
  promptBox.TextChanged+=(o,e)=>{
   T("Hint").Visibility=promptBox.Text.Length==0?Visibility.Visible:Visibility.Collapsed;
   B("Example").Visibility=String.IsNullOrWhiteSpace(promptBox.Text)||examples.Contains(promptBox.Text)?Visibility.Visible:Visibility.Hidden;
  };
  B("Example").Click+=(o,e)=>promptBox.Text=examples[example++%examples.Length];
  B("Preview").Click+=(o,e)=>Create("preview");
  B("Extend").Click+=(o,e)=>Create("extend");
  B("Redo").Click+=(o,e)=>Create("regenerate");
  B("Winner").Click+=(o,e)=>{
   string pick=folder;
   foreach(string d in Family(pick))if(d!=pick)File.Delete(Path.Combine(d,"best"));
   File.WriteAllText(Path.Combine(pick,"best"),"1");
   foreach(ListBoxItem item in list.Items)((TextBlock)((StackPanel)item.Content).Children[1]).Text=Subtitle((string)item.Tag);
   Controls();Status("Favorite saved. Choose MP3 or WAV to save a copy.");
  };
  B("Compare").Click+=(o,e)=>{
   string[] group=Family(folder);if(group.Length<2)return;
   string next=group[(Array.IndexOf(group,folder)+1)%group.Length];
   var it=list.Items.Cast<ListBoxItem>().First(x=>(string)x.Tag==next);
   resumeAt=player.Position;
   list.SelectedItem=it;list.ScrollIntoView(it);
  };
  list.SelectionChanged+=(o,e)=>{var it=list.SelectedItem as ListBoxItem;if(it==null)return;string d=(string)it.Tag;Listen(Path.Combine(d,"song.wav"),NameOf(d)+"   ·   "+Read(Path.Combine(d,"label.txt")),d,false);};
  B("Play").Click+=(o,e)=>Toggle(!playing);B("Wav").Click+=(o,e)=>Save("wav");B("Mp3").Click+=(o,e)=>Save("mp3");
  B("Folder").Click+=(o,e)=>Process.Start("explorer.exe",Q(songs));
  B("Lyrics").Click+=(o,e)=>new Window{Owner=w,Title="Lyrics",Width=490,Height=580,WindowStartupLocation=WindowStartupLocation.CenterOwner,Content=new TextBox{Text=Read(Path.Combine(folder,"lyrics.txt")),IsReadOnly=true,TextWrapping=TextWrapping.Wrap,VerticalScrollBarVisibility=ScrollBarVisibility.Auto,Padding=new Thickness(24),FontSize=17}}.ShowDialog();
  player.MediaOpened+=(o,e)=>{
   if(!resumeAt.HasValue)return;
   var pos=resumeAt.Value;resumeAt=null;
   player.Position=player.NaturalDuration.HasTimeSpan&&pos>=player.NaturalDuration.TimeSpan?TimeSpan.Zero:pos;
   Toggle(true);
  };
  player.MediaEnded+=(o,e)=>{Toggle(false);player.Position=TimeSpan.Zero;};
  player.MediaFailed+=(o,e)=>{resumeAt=null;Toggle(false);Status("Playback failed. "+e.ErrorException.Message);};
  seek.ValueChanged+=(o,e)=>{if(!updating&&player.NaturalDuration.HasTimeSpan)player.Position=TimeSpan.FromSeconds(seek.Value);};
  var tick=new DispatcherTimer{Interval=TimeSpan.FromMilliseconds(300)};
  tick.Tick+=(o,e)=>{
    if(working!=null){string note=Read(Path.Combine(working,"progress.txt"));if(note!="")Status(part+note);}
    if(player.NaturalDuration.HasTimeSpan){
     updating=true;seek.Maximum=player.NaturalDuration.TimeSpan.TotalSeconds;seek.Value=player.Position.TotalSeconds;updating=false;
     T("Time").Text=Clock(seek.Value)+" / "+Clock(seek.Maximum);
    }
  };tick.Start();
  Get<ListBox>("Takes").SelectionChanged+=(o,e)=>{if(!busy)UpdateCreate();};
  UpdateCreate();
  B("Create").Click+=(o,e)=>Create("new");LoadSongs(null);Page(false);
  Status(Ready()?"Songs are saved automatically on this computer.":"First use downloads the music tools and requires a compatible NVIDIA GPU.");
  w.Closing+=(o,e)=>{if(busy&&MessageBox.Show(w,"Song creation is still running. Close the window and let it finish in the background?","Byte Idol",MessageBoxButton.YesNo)!=MessageBoxResult.Yes)e.Cancel=true;};
 }
 [STAThread] static int Main(string[] args){
  try{var app=new Application();var lab=new ByteIdol();lab.Init();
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
  }catch(Exception ex){if(args.Contains("--check"))File.WriteAllText(Path.Combine(home,"check.log"),ex.ToString());else MessageBox.Show(ex.Message,"Byte Idol");return 1;}
 }
}
