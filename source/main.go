package main
import (
 "embed"
 "fmt"
 "os"
 "os/exec"
 "path/filepath"
 "syscall"
 "unsafe"
)
//go:embed payload/*
var content embed.FS
func msg(s string){
 title,_:=syscall.UTF16PtrFromString("HebrewInk")
 body,_:=syscall.UTF16PtrFromString(s)
 syscall.NewLazyDLL("user32.dll").NewProc("MessageBoxW").Call(0,uintptr(unsafe.Pointer(body)),uintptr(unsafe.Pointer(title)),0x10)
}
func exists(path string)bool{_,e:=os.Stat(path);return e==nil}
func run()error{
 exe,e:=os.Executable();if e!=nil{return e}
 folder:=filepath.Dir(exe)
 if !(exists(filepath.Join(folder,"ready.flag"))&&exists(filepath.Join(folder,"runtime","pythonw.exe"))){
   local:=os.Getenv("LOCALAPPDATA");if local==""{return fmt.Errorf("LOCALAPPDATA not found")}
   folder=filepath.Join(local,"HebrewInk")
 }
 if e=os.MkdirAll(folder,0755);e!=nil{return e}
 files,e:=content.ReadDir("payload");if e!=nil{return e}
 for _,f:=range files{if f.IsDir(){continue};b,e:=content.ReadFile("payload/"+f.Name());if e!=nil{return e};if e=os.WriteFile(filepath.Join(folder,f.Name()),b,0644);e!=nil{return e}}
 if exists(filepath.Join(folder,"ready.flag"))&&exists(filepath.Join(folder,"runtime","pythonw.exe")){
   c:=exec.Command(filepath.Join(folder,"runtime","pythonw.exe"),filepath.Join(folder,"app.py"));c.Dir=folder;return c.Start()
 }
 c:=exec.Command("powershell.exe","-NoProfile","-ExecutionPolicy","Bypass","-File",filepath.Join(folder,"Setup.ps1"));c.Dir=folder
 c.SysProcAttr=&syscall.SysProcAttr{CreationFlags:0x00000010}
 return c.Start()
}
func main(){if e:=run();e!=nil{msg(e.Error())}}
