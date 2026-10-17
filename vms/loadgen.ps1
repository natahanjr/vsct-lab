# VSCT Lab benign volume generator for win-ep-1 (Windows endpoint).
#
# Emits benign events at a controlled rate from two sources:
#   proc -- short-lived process spawns (1x Security 4688 with command line each)
#   ps   -- lightweight PowerShell runs (script-block 4104 + 4688)
#
# Implementation note (2026-10-17, v2): the Start-Process-based emitter was
# structurally too slow for the medium/high regimes on this VM — measured
# ceilings were ~8-9 events/s (proc-only: -WindowStyle Hidden costs ~60 ms per
# call) and ~1.6 events/s (powershell children cost ~0.6 s each), which made a
# 60-eps target unreachable. v2 is a small Add-Type C# class with two worker
# threads that spawn via ProcessStartInfo{UseShellExecute=$false,
# CreateNoWindow=$true} (~10 ms/call) and pace themselves to their target
# rates. timeBeginPeriod(1) keeps the pacing granularity at ~1-2 ms. Verified
# on this VM: each spawn gets a conhost anyway (2x Security 4688 per emission =
# ~2 archived docs); the agent's eventchannel ingest saturates ~20-25 events/s
# (it lags, it does not lose events, and 5-min windows absorb the lag); ps
# children cost ~3.6 s each, so -PsCap (default 0.1/s) keeps a token PowerShell
# presence while the proc side (-ProcThreads workers) carries the volume.
#
# The CSV timeline (10-s buckets) records what was *requested*; the actual
# ingested eps is always measured later from the Wazuh archives.
#
# Usage (runs on the VM, deployed via scp):
#   powershell -NoProfile -ExecutionPolicy Bypass -File loadgen.ps1 -Regime low -Duration 310 -Out C:\Users\labadmin\loadgen-low.csv
#   powershell -NoProfile -ExecutionPolicy Bypass -File loadgen.ps1 -Rate 10 -Duration 600 -Out C:\Users\labadmin\loadgen-med.csv
#
# Regime presets (requested events/sec): low=0.5, medium=10, high=60

param(
  [double]$Rate = $null,
  [ValidateSet('low', 'medium', 'high')][string]$Regime = $null,
  [double]$Duration = 600,
  [Parameter(Mandatory = $true)][string]$Out,
  [double]$ProcShare = 0.95,
  [double]$PsCap = 0.1,
  [int]$ProcThreads = 2,
  [int]$Seed = 20261020
)

$ErrorActionPreference = 'Continue'
$presets = @{ low = 0.5; medium = 10.0; high = 60.0 }
# NOTE: [double]$Rate defaults coerce $null to 0, so never test $Rate for
# $null — use $PSBoundParameters to know whether the caller passed -Rate.
if (-not $PSBoundParameters.ContainsKey('Rate')) {
  if ($Regime) { $Rate = $presets[$Regime] } else { throw 'give -Rate or -Regime' }
}
if ($ProcShare -lt 0 -or $ProcShare -gt 1) { throw '-ProcShare must be in [0,1]' }

Add-Type -TypeDefinition @'
using System;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Threading;

public class VsctEmitter {
    public long ProcCount;
    public long PsCount;
    public long FailCount;
    private volatile bool _run = false;
    private Thread[] _tps;
    private Thread _ts;

    [DllImport("winmm.dll")]
    private static extern uint timeBeginPeriod(uint uPeriod);
    [DllImport("winmm.dll")]
    private static extern uint timeEndPeriod(uint uPeriod);

    public void Start(double procRate, double psRate, int procThreads, int seed) {
        _run = true;
        timeBeginPeriod(1);
        if (procRate > 0 && procThreads > 0) {
            _tps = new Thread[procThreads];
            for (int i = 0; i < procThreads; i++) {
                double per = procRate / procThreads;
                int s = seed + 10 + i;
                _tps[i] = new Thread(delegate() { Loop(per, s, true); });
                _tps[i].IsBackground = true;
                _tps[i].Start();
            }
        }
        if (psRate > 0) {
            _ts = new Thread(delegate() { Loop(psRate, seed + 1, false); });
            _ts.IsBackground = true;
            _ts.Start();
        }
    }

    public void Stop() {
        _run = false;
        if (_tps != null) { foreach (Thread t in _tps) t.Join(8000); }
        if (_ts != null) _ts.Join(8000);
        timeEndPeriod(1);
    }

    private static readonly string[] ProcExe = new string[] {
        @"C:\Windows\System32\whoami.exe",
        @"C:\Windows\System32\hostname.exe",
        @"C:\Windows\System32\cmd.exe",
        @"C:\Windows\System32\cmd.exe",
        @"C:\Windows\System32\where.exe"
    };
    private static readonly string[] ProcArgs = new string[] {
        "",
        "",
        "/c ver",
        "/c echo benign lab item",
        "cmd.exe"
    };
    private const string PsExe = @"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe";
    private const string PsArgs = "-NoProfile -NonInteractive -Command \"Get-Date | Out-Null; 1 + 1 | Out-Null\"";

    private void Loop(double rate, int seed, bool proc) {
        Random rand = new Random(seed);
        Stopwatch sw = Stopwatch.StartNew();
        double inv = 1000.0 / rate;   // ms between spawns
        double next = 0.0;
        while (_run) {
            double t = sw.Elapsed.TotalMilliseconds;
            if (t < next) {
                int ms = (int)(next - t);
                Thread.Sleep(ms > 1 ? ms : 1);
                continue;
            }
            try {
                ProcessStartInfo psi;
                if (proc) {
                    int i = rand.Next(ProcExe.Length);
                    psi = MkPsi(ProcExe[i], ProcArgs[i]);
                } else {
                    psi = MkPsi(PsExe, PsArgs);
                }
                using (Process p = Process.Start(psi)) { }
                if (proc) Interlocked.Increment(ref ProcCount);
                else Interlocked.Increment(ref PsCount);
            } catch {
                Interlocked.Increment(ref FailCount);
            }
            next += inv;
            if (next < t) next = t;   // never burst-catch-up: rate = min(target, achievable)
        }
    }

    private static ProcessStartInfo MkPsi(string file, string args) {
        ProcessStartInfo psi = new ProcessStartInfo(file, args);
        psi.UseShellExecute = false;
        psi.CreateNoWindow = true;
        return psi;
    }
}
'@

# ps children cost ~3.6 s each on this VM (measured 2026-10-17), so cap their
# rate well below the proportional share: a constant presence without melting
# the 2 vCPUs; the proc side absorbs the rest on -ProcThreads workers.
$psRate = [Math]::Min($Rate * (1 - $ProcShare), $PsCap)
$procRate = $Rate - $psRate

$emitter = New-Object VsctEmitter
$emitter.Start($procRate, $psRate, $ProcThreads, $Seed)

$writer = [System.IO.StreamWriter]::new($Out, $false)
$writer.WriteLine('utc,requested_eps,emitted,proc,ps,fail')
$writer.Flush()

Write-Host ("loadgen: requesting {0} eps for {1}s (proc-rate={2:N2}/s x{3} ps-rate={4:N2}/s) -> {5}" -f `
  $Rate, $Duration, $procRate, $ProcThreads, $psRate, $Out)

$sw = [System.Diagnostics.Stopwatch]::StartNew()
$prev = @{ proc = 0L; ps = 0L; fail = 0L }
$nextReportSec = 10.0
try {
  while ($sw.Elapsed.TotalSeconds -lt $Duration) {
    Start-Sleep -Milliseconds 500
    if ($sw.Elapsed.TotalSeconds -ge $nextReportSec) {
      $p = $emitter.ProcCount; $s = $emitter.PsCount; $f = $emitter.FailCount
      $d0 = $p - $prev.proc; $d1 = $s - $prev.ps; $d2 = $f - $prev.fail
      $writer.WriteLine(('{0},{1},{2},{3},{4},{5}' -f `
        (Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ'),
        $Rate, ($d0 + $d1), $d0, $d1, $d2))
      $writer.Flush()
      $prev = @{ proc = $p; ps = $s; fail = $f }
      $nextReportSec += 10.0
    }
  }
} finally {
  $emitter.Stop()
  $writer.Close()
  $total = $emitter.ProcCount + $emitter.PsCount
  Write-Host ("loadgen done: emitted {0} (proc={1} ps={2} fail={3})" -f `
    $total, $emitter.ProcCount, $emitter.PsCount, $emitter.FailCount)
}
