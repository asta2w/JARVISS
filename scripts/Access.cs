// Worker de escopo unitário. Entradas JSON via stdin. Sem foco, teclado global ou clipboard.
using System;
using System.Text;
using System.Threading;
using System.Collections.Generic;
using System.Web.Script.Serialization;
using System.Runtime.InteropServices;
using System.Windows.Automation;
using E=System.Windows.Automation.AutomationElement;

public class Request {
    public long hwnd;
    public int pid;
    public string title;
    public Row target;
    public string desired;
    public string text;
    public bool capture;
}
public class Row {
    public string id,type,name,state,action,runtime;
    public bool Matches(Row r) {
        return id==r.id && type==r.type && name==r.name && state==r.state &&
               action==r.action && runtime==r.runtime;
    }
}
public static class Access {
    [DllImport("user32.dll",CharSet=CharSet.Unicode,EntryPoint="SendMessageTimeoutW")]
    static extern IntPtr Send(IntPtr hwnd,uint msg,IntPtr wp,IntPtr lp,uint flags,uint timeout,out IntPtr result);
    [DllImport("user32.dll",CharSet=CharSet.Unicode,EntryPoint="SendMessageTimeoutW")]
    static extern IntPtr SendString(IntPtr hwnd,uint msg,IntPtr wp,string lp,uint flags,uint timeout,out IntPtr result);
    [DllImport("user32.dll")] static extern bool IsChild(IntPtr parent,IntPtr child);
    [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr hwnd,out uint id);
    [DllImport("user32.dll",EntryPoint="GetWindowLongW")] static extern int Style(IntPtr hwnd,int index);

    [DllImport("user32.dll")] static extern bool PrintWindow(IntPtr hwnd,IntPtr hdc,uint flags);
    [DllImport("user32.dll")] static extern bool GetWindowRect(IntPtr hwnd,out Rect rect);
    [DllImport("user32.dll")] static extern bool IsIconic(IntPtr hwnd);
    [DllImport("user32.dll")] static extern bool SetProcessDpiAwarenessContext(IntPtr ctx);
    [StructLayout(LayoutKind.Sequential)] struct Rect { public int l,t,r,b; }
    static void Capture(Request req) {
        SetProcessDpiAwarenessContext((IntPtr)(-4));
        IntPtr h=(IntPtr)req.hwnd;
        uint pid; Rect rect;
        GetWindowThreadProcessId(h,out pid);
        Check(h!=IntPtr.Zero && pid==req.pid && !IsIconic(h));
        Check(GetWindowRect(h,out rect));
        int width=rect.r-rect.l,height=rect.b-rect.t;
        Check(width>=16 && height>=16 && (long)width*height<=16588800);
        using(var bmp=new System.Drawing.Bitmap(width,height,System.Drawing.Imaging.PixelFormat.Format24bppRgb)){
            using(var g=System.Drawing.Graphics.FromImage(bmp)){
                IntPtr dc=g.GetHdc();
                try { Check(PrintWindow(h,dc,2)); } finally { g.ReleaseHdc(dc); }
            }
            GetWindowThreadProcessId(h,out pid);
            Check(pid==req.pid);
            using(var stream=Console.OpenStandardOutput()) bmp.Save(stream,System.Drawing.Imaging.ImageFormat.Png);
        }
    }
    static void Check(bool ok) { if(!ok) throw new InvalidOperationException("Estado divergente"); }
    static string Normalize(string text) {return (text??"").Replace("\r\n","\n").Replace('\r','\n').TrimEnd('\n');}
    static string Content(E node) {
        object pattern;
        if(node.TryGetCurrentPattern(TextPattern.Pattern,out pattern))
            return Normalize(((TextPattern)pattern).DocumentRange.GetText(1401));
        if(node.TryGetCurrentPattern(ValuePattern.Pattern,out pattern))
            return Normalize(((ValuePattern)pattern).Current.Value);
        return "";
    }
    static bool Editable(E node,Request req) {
        var info=node.Current;
        string cls=info.ClassName.ToLowerInvariant();
        if(!(cls=="edit" || cls.StartsWith("richedit"))) return false;
        var handle=(IntPtr)info.NativeWindowHandle;
        uint pid;
        GetWindowThreadProcessId(handle,out pid);
        return info.IsEnabled && !info.IsPassword && pid==req.pid &&
            IsChild((IntPtr)req.hwnd,handle) && (Style(handle,-16) & (0x20|0x800))==0;
    }
    static Row Describe(E n,Request req,out object pattern) {
        var info=n.Current;
        pattern=null;
        var kind=info.ControlType.ProgrammaticName.Substring(12);
        var row=new Row {type=kind,name=info.Name??"",action="",state=""};
        if(kind=="Document" && !Editable(n,req)) {
            // Ler os controles descendentes em vez de todo o documento.
        } else if(kind=="Edit" || kind=="Document") {
            row.state=Content(n);
            if(row.state.Length>1400) row.state=row.state.Substring(0,1400)+"…";
            else if(Editable(n,req)) row.action="append";
        } else if(info.IsEnabled && (kind=="CheckBox" || kind=="Button") &&
                  n.TryGetCurrentPattern(TogglePattern.Pattern,out pattern)) {
            row.action="toggle";
            row.state=((TogglePattern)pattern).Current.ToggleState.ToString();
        } else if(info.IsEnabled && kind=="TabItem" &&
                  n.TryGetCurrentPattern(SelectionItemPattern.Pattern,out pattern)) {
            row.action="select";
            row.state=((SelectionItemPattern)pattern).Current.IsSelected.ToString();
        } else if(info.IsEnabled && n.TryGetCurrentPattern(ScrollPattern.Pattern,out pattern) &&
                  ((ScrollPattern)pattern).Current.VerticallyScrollable) {
            row.action="scroll";
            row.state=((ScrollPattern)pattern).Current.VerticalScrollPercent.ToString();
        }
        if(row.name.Length>140) row.name=row.name.Substring(0,139)+"…";
        if(row.name.Length==0 && row.action=="" && row.state=="") return null;
        row.runtime=String.Join(",",n.GetRuntimeId());
        return row;
    }

    sealed class StaleTarget : Exception {}
    static object Act(E root,E node,Row row,object p,Request req) {
        Check(root.Current.Name==req.title && root.Current.ProcessId==req.pid);
        // Código 3 é exclusivo de divergências anteriores a qualquer efeito.
        if(!row.Matches(req.target)) throw new StaleTarget();
        Check(!node.Current.IsOffscreen && node.Current.IsEnabled && !node.Current.IsPassword);
        if(req.desired=="locate") {
            Rect area;
            Check(GetWindowRect((IntPtr)req.hwnd,out area));
            var r=node.Current.BoundingRectangle;
            Check(r.Width>0 && r.Height>0 && r.Left>=area.l-2 && r.Top>=area.t-2 &&
                r.Right<=area.r+2 && r.Bottom<=area.b+2);
            int x=(int)(r.Left+r.Width/2),y=(int)(r.Top+r.Height/2);
            return new {id=row.id,type=row.type,name=row.name,screenX=x,screenY=y,
                px=(int)Math.Round(100.0*(x-area.l)/(area.r-area.l)),py=(int)Math.Round(100.0*(y-area.t)/(area.b-area.t))};
        }
        string after="",expected=req.desired;
        if(row.action=="toggle") {
            Check((expected=="On" || expected=="Off") && (row.state=="On" || row.state=="Off"));
            if(row.state!=expected) ((TogglePattern)p).Toggle();
        } else if(row.action=="select") {
            Check(expected=="True");
            if(row.state!=expected) ((SelectionItemPattern)p).Select();
        } else if(row.action=="scroll") {
            Check(expected=="up" || expected=="down");
            ((ScrollPattern)p).Scroll(ScrollAmount.NoAmount,expected=="up"?ScrollAmount.LargeDecrement:ScrollAmount.LargeIncrement);
        } else if(row.action=="append") {
            Check(expected=="append" && Editable(node,req) && !String.IsNullOrWhiteSpace(req.text) &&
                  req.text.Length<=800 && !req.text.Contains("\0") && Content(node)==row.state);
            var handle=(IntPtr)node.Current.NativeWindowHandle;
            var extra=(row.state.Length==0?"":"\r\n")+Normalize(req.text).Replace("\n","\r\n");
            expected=Normalize(row.state+extra);
            Check(expected.Length<=1380);
            IntPtr result;
            // EM_SETSEL no fim do campo e EM_REPLACESEL com desfazer habilitado.
            Check(Send(handle,0xB1,(IntPtr)Int32.MaxValue,(IntPtr)Int32.MaxValue,2,500,out result)!=IntPtr.Zero);
            Check(Editable(node,req) && Content(node)==row.state);
            Check(SendString(handle,0xC2,(IntPtr)1,extra,2,500,out result)!=IntPtr.Zero);
        } else throw new InvalidOperationException();
        bool ok=false;
        for(int i=0;i<10 && !ok;i++) {
            Thread.Sleep(35);
            if(row.action=="append") after=Content(node);
            else if(row.action=="toggle") after=((TogglePattern)p).Current.ToggleState.ToString();
            else if(row.action=="select") after=((SelectionItemPattern)p).Current.IsSelected.ToString();
            else after=((ScrollPattern)p).Current.VerticalScrollPercent.ToString();
            ok=row.action=="scroll" ? (expected=="up"?Double.Parse(after)<Double.Parse(row.state):Double.Parse(after)>Double.Parse(row.state)) : after==expected;
        }
        Check(ok && root.Current.ProcessId==req.pid && node.Current.Name==row.name && String.Join(",",node.GetRuntimeId())==row.runtime);
        return new { name=row.name, before=row.action=="append" ? row.state.Length+" caracteres" : row.state,
                     after=row.action=="append" ? after.Length+" caracteres" : after, verified=true };
    }

    static object Run(Request req) {
        SetProcessDpiAwarenessContext((IntPtr)(-4));
        E root=E.FromHandle((IntPtr)req.hwnd);
        Check(root.Current.ProcessId==req.pid && root.Current.Name==req.title && !root.Current.IsOffscreen);
        var q=new Queue<E>();
        q.Enqueue(root);
        var rows=new List<Row>();
        var walker=TreeWalker.ControlViewWalker;
        int seen=0,budget=5400;
        while(q.Count>0 && seen++<220 && rows.Count<45 && budget>0) {
            E n=q.Dequeue();
            var info=n.Current;
            if(info.IsOffscreen || info.IsPassword || info.ProcessId!=req.pid) continue;
            object p;
            var row=Describe(n,req,out p);
            if(row!=null) {
                row.id=(rows.Count+1).ToString();
                if(req.target!=null && row.id==req.target.id) return Act(root,n,row,p,req);
                rows.Add(row);
                budget-=row.name.Length+row.state.Length+60;
            }
            if(info.ControlType==ControlType.Edit || (info.ControlType==ControlType.Document && row!=null && row.action=="append")) continue;
            for(E child=walker.GetFirstChild(n);child!=null && seen+q.Count<220;child=walker.GetNextSibling(child))
                q.Enqueue(child);
        }
        if(req.target!=null) throw new StaleTarget();
        return new {controls=rows,limited=(q.Count>0 || seen>=220 || budget<=0)};
    }

    [STAThread]
    public static int Main() {
        try {
            Console.OutputEncoding=new UTF8Encoding(false);
            var json=new JavaScriptSerializer();
            var req=json.Deserialize<Request>(Console.ReadLine());
            if(req.capture) { Capture(req);return 0; }
            Console.WriteLine(json.Serialize(Run(req)));
            return 0;
        } catch(StaleTarget) {return 3;}
        catch(Exception ex) { Console.Error.WriteLine(ex.GetType().Name);return 2; }
    }
}
