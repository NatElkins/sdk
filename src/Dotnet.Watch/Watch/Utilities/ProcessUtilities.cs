// Licensed to the .NET Foundation under one or more agreements.
// The .NET Foundation licenses this file to you under the MIT license.

namespace Microsoft.DotNet.Watch;

internal static class ProcessUtilities
{
    public const int SIGKILL = 9;
    public const int SIGTERM = 15;

    public static string? SendWindowsCtrlBreakEvent(int processId)
    {
        ArgumentOutOfRangeException.ThrowIfNegativeOrZero(processId);
        const uint CTRL_BREAK_EVENT = 1;

        // CTRL_C_EVENT succeeds without delivering a signal when a process group is specified.
        // https://learn.microsoft.com/windows/console/generateconsolectrlevent
        return GenerateConsoleCtrlEvent(CTRL_BREAK_EVENT, (uint)processId) ? null : GetLastPInvokeErrorMessage();

        [DllImport("kernel32.dll", SetLastError = true)]
        [return: MarshalAs(UnmanagedType.Bool)]
        static extern bool GenerateConsoleCtrlEvent(uint dwCtrlEvent, uint dwProcessGroupId);
    }

    public static string? SendPosixSignal(int processId, int signal)
    {
        return sys_kill(processId, signal) == 0 ? null : GetLastPInvokeErrorMessage();

        [DllImport("libc", SetLastError = true, EntryPoint = "kill")]
        static extern int sys_kill(int pid, int sig);
    }

    private static string GetLastPInvokeErrorMessage()
    {
        var error = Marshal.GetLastPInvokeError();
#if NET10_0_OR_GREATER
        return $"{Marshal.GetPInvokeErrorMessage(error)} (code {error})";
#else
        return $"error code {error}";
#endif
    }
}
