// Reads this PC's hardware and opens the Game Recommender with the result.
// Needs no admin rights, installs nothing, and reads no names, serials or files.
// C# 5 only: it's built with the compiler that ships with Windows.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.Management;
using System.Text;
using Microsoft.Win32;

static partial class PcScan
{
    const string DisplayAdapters =
        @"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}";

    static int Main(string[] args)
    {
        try
        {
            string cpu = null;
            long threads = 0;
            foreach (var o in Query("SELECT Name, NumberOfLogicalProcessors FROM Win32_Processor"))
            {
                cpu = cpu ?? Text(o["Name"]);
                threads += Convert.ToInt64(o["NumberOfLogicalProcessors"]);
            }

            double ram = 0;
            foreach (var o in Query("SELECT TotalPhysicalMemory FROM Win32_ComputerSystem"))
                // Windows hides a little reserved memory, so round up to whole GB.
                ram = Math.Ceiling(Convert.ToDouble(o["TotalPhysicalMemory"]) / Gb);

            var memory = VideoMemory();
            var gpus = new List<string>();
            double vram = 0;
            foreach (var o in Query("SELECT Name FROM Win32_VideoController"))
            {
                string name = Text(o["Name"]);
                if (name.Length == 0 || gpus.Contains(name)) continue;
                gpus.Add(name);
                double size;
                if (memory.TryGetValue(name, out size)) vram = Math.Max(vram, size);
            }
            string gpu = string.Join(" + ", gpus);

            Console.WriteLine("Your PC");
            Console.WriteLine("  Processor     " + cpu + " (" + threads + " threads)");
            Console.WriteLine("  Memory        " + Number(ram) + " GB");
            Console.WriteLine("  Graphics      " + gpu);
            if (vram > 0) Console.WriteLine("  Video memory  " + Number(vram) + " GB");

            string json = "{\"v\":1,\"os\":\"windows\",\"cpu\":" + Quote(cpu)
                + ",\"threads\":" + threads + ",\"ram\":" + Number(ram)
                + ",\"gpu\":" + Quote(gpu) + ",\"vram\":" + (vram > 0 ? Number(vram) : "null") + "}";
            string data = Convert.ToBase64String(Encoding.UTF8.GetBytes(json))
                .TrimEnd('=').Replace('+', '-').Replace('/', '_');
            string url = Site + "/#pc=" + data;

            if (args.Length > 0 && args[0] == "--print")
            {
                Console.WriteLine(url);
                return 0;
            }
            Console.WriteLine();
            Console.WriteLine("Opening " + Site + " ...");
            Process.Start(new ProcessStartInfo(url) { UseShellExecute = true });
            System.Threading.Thread.Sleep(3000);
            return 0;
        }
        catch (Exception e)
        {
            Console.WriteLine("Sorry, the scan failed: " + e.Message);
            Console.WriteLine("You can still type your specs in on the website. Press Enter to close.");
            Console.ReadLine();
            return 1;
        }
    }

    const double Gb = 1024.0 * 1024 * 1024;

    static IEnumerable<ManagementBaseObject> Query(string wql)
    {
        using (var searcher = new ManagementObjectSearcher(wql))
            foreach (var o in searcher.Get())
                yield return o;
    }

    // WMI's AdapterRAM tops out at 4 GB, so read what the driver registered.
    // Integrated graphics usually have no entry.
    static Dictionary<string, double> VideoMemory()
    {
        var found = new Dictionary<string, double>();
        using (var root = Registry.LocalMachine.OpenSubKey(DisplayAdapters))
        {
            if (root == null) return found;
            foreach (string id in root.GetSubKeyNames())
            {
                try
                {
                    using (var key = root.OpenSubKey(id))
                    {
                        if (key == null) continue;
                        object name = key.GetValue("DriverDesc");
                        object size = key.GetValue("HardwareInformation.qwMemorySize");
                        if (name != null && size is long)
                            found[Text(name)] = Math.Round((long)size / Gb, 1);
                    }
                }
                catch (System.Security.SecurityException) { } // "Properties" is admin-only
            }
        }
        return found;
    }

    static string Text(object value)
    {
        return (value == null ? "" : value.ToString()).Trim();
    }

    static string Number(double n)
    {
        return n.ToString("0.##", CultureInfo.InvariantCulture);
    }

    static string Quote(string s)
    {
        var b = new StringBuilder("\"");
        foreach (char c in s ?? "")
        {
            if (c == '"' || c == '\\') b.Append('\\').Append(c);
            else if (c < ' ') b.Append(' ');
            else b.Append(c);
        }
        return b.Append('"').ToString();
    }
}
