using System;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Diagnostics;
using System.Windows.Forms;
class Installer {
 [STAThread] static int Main(string[] args){
  try{
   string dir=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"SongLabCommunity",args.Length>0 && args[0]=="--check" ? "Test-"+Guid.NewGuid().ToString("N") : "App-1.0");
   string exe=Path.Combine(dir,"Song Lab.exe");
   if(!File.Exists(Path.Combine(dir,"extracted.ok"))||!File.Exists(exe)){
    Directory.CreateDirectory(dir);
    using(var src=Assembly.GetExecutingAssembly().GetManifestResourceStream("app.zip"))
    using(var zip=new ZipArchive(src,ZipArchiveMode.Read)){
     foreach(var entry in zip.Entries){
      string target=Path.GetFullPath(Path.Combine(dir,entry.FullName));
      if(!target.StartsWith(dir+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase))throw new InvalidDataException();
      Directory.CreateDirectory(Path.GetDirectoryName(target));
      entry.ExtractToFile(target,true);
     }
    }
    File.WriteAllText(Path.Combine(dir,"extracted.ok"),"1");
   }
   if(args.Length>0&&args[0]=="--check"){
    using(var test=Process.Start(exe,"--check")){test.WaitForExit();return test.ExitCode;}
   }
   string menu=Environment.GetFolderPath(Environment.SpecialFolder.Programs);
   dynamic shell=Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
   dynamic shortcut=shell.CreateShortcut(Path.Combine(menu,"Song Lab Community.lnk"));
   shortcut.TargetPath=exe;shortcut.WorkingDirectory=dir;shortcut.Save();
   Process.Start(exe);return 0;
  }catch(Exception e){if(args.Length==0)MessageBox.Show(e.Message,"Song Lab setup");return 1;}
 }
}
