// csc /target:winexe /optimize+ /codepage:65001 /win32icon:web\QuimTex.ico QuimTex.cs
// Inicializador do QuimTex para Windows. Os caminhos são relativos ao executável.
using System;
using System.IO;
using System.Diagnostics;
using System.Windows.Forms;
using System.Reflection;

[assembly: AssemblyTitle("QuimTex")]
[assembly: AssemblyProduct("QuimTex")]
[assembly: AssemblyDescription("Editor LaTeX local")]

class QuimTex {
    [STAThread]
    static int Main(string[] args) {
        try {
            string app = AppDomain.CurrentDomain.BaseDirectory;
            string exe = Path.Combine(app, @"runtime\python\pythonw.exe");
            string java = Path.Combine(app, @"runtime\java");
            string tex = Path.Combine(app, @"runtime\tex\miktex\bin\x64");
            foreach (string arq in new string[] {
                exe, Path.Combine(app, "editor.pyw"), Path.Combine(app, @"runtime\python\python314._pth"),
                Path.Combine(java, @"bin\java.exe"), Path.Combine(tex, "pdflatex.exe")
            }) {
                if (!File.Exists(arq)) throw new FileNotFoundException("Falta um arquivo da pasta do QuimTex.\n" + arq);
            }
            string entrada = "-X utf8 editor.pyw";
            if (args.Length > 0 && Directory.Exists(args[0])) {
                entrada += " \"" + Path.Combine(Path.GetFullPath(args[0]), ".") + "\"";
            }
            var inicio = new ProcessStartInfo(exe, entrada) {
                WorkingDirectory = app, UseShellExecute = false, CreateNoWindow = true
            };
            var env = inicio.EnvironmentVariables;
            env["JAVA_HOME"] = java;
            env["PATH"] = Path.Combine(java, "bin") + ";" + tex + ";" + env["PATH"];
            env.Remove("PYTHONHOME");
            env.Remove("PYTHONPATH");
            using (Process filho = Process.Start(inicio)) {
                filho.WaitForExit();
                if (filho.ExitCode != 0) {
                    MessageBox.Show("O QuimTex foi encerrado com erro. Confira a pasta runtime e o WebView2 do Windows.",
                                    "QuimTex", MessageBoxButtons.OK, MessageBoxIcon.Error);
                }
                return filho.ExitCode;
            }
        } catch (Exception e) {
            MessageBox.Show(e.Message, "QuimTex", MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }
    }
}
