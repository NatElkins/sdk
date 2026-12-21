#!/usr/bin/env python3
"""Verify the standalone watch build and focused bridge units with an isolated SDK fixture."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
DOTNET = ROOT / ".dotnet" / "dotnet"
WATCH_PROJECT = "src/Dotnet.Watch/dotnet-watch/dotnet-watch.csproj"
TEST_PROJECT = "test/dotnet-watch.Tests/dotnet-watch.Tests.csproj"
FILTER = "|".join(
    "FullyQualifiedName~" + name
    for name in (
        "FSharpHotReloadServiceTests",
        "FSharpReflectionHostTests",
        "FSharpSdkCompilerTests",
        "FileWatcherTests",
    )
)


def run(arguments, **kwargs):
    subprocess.run([str(value) for value in arguments], cwd=ROOT, check=True, **kwargs)


def main():
    run(["bash", "eng/common/dotnet.sh", "--info"])
    versions = ET.parse(ROOT / "eng/Version.Details.props").getroot()
    runtime = versions.findtext(".//MicrosoftNETCorePlatformsPackageVersion")
    aspnet = versions.findtext(".//MicrosoftAspNetCoreComponentsSdkAnalyzersPackageVersion")
    test_host = ET.parse(ROOT / "eng/ManualVersions.props").findtext(".//Net110PackageVersion")
    if not runtime or not aspnet or not test_host:
        raise RuntimeError("The SDK test runtime versions are absent.")
    run([ROOT / "eng/dotnetup/dotnetup", "runtime", "install",
         f"runtime@{runtime}", f"aspnetcore@{aspnet}", f"runtime@{test_host}", "--install-path", ROOT / ".dotnet",
         "--untracked", "--no-progress"])
    run([DOTNET, "build", WATCH_PROJECT, "-c", "Release", "-p:SdkTargetFramework=net10.0", "-v:minimal"])
    run([DOTNET, "build", WATCH_PROJECT, "-c", "Release", "-v:minimal"])
    framework = subprocess.check_output(
        [str(DOTNET), "msbuild", WATCH_PROJECT, "-getProperty:TargetFramework"], cwd=ROOT, text=True
    ).strip()
    sdk = subprocess.check_output([str(DOTNET), "--version"], cwd=ROOT, text=True).strip()
    scratch = ROOT / "artifacts/tmp"
    scratch.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="fsharp-watch-units-", dir=scratch) as temporary:
        artifacts = Path(temporary) / "artifacts"
        fixture = artifacts / "bin/redist/Release/dotnet"
        shutil.copytree(ROOT / ".dotnet", fixture, symlinks=True)
        watch = fixture / f"sdk/{sdk}/DotnetTools/dotnet-watch/{sdk}/tools/{framework}/any"
        if watch.exists():
            shutil.rmtree(watch)
        shutil.copytree(ROOT / f"artifacts/bin/dotnet-watch/Release/{framework}", watch)
        environment = dict(os.environ, DOTNET_SDK_ARTIFACTS_DIR=str(artifacts))
        run([DOTNET, "scripts/RunTests.cs", "--", "--project", TEST_PROJECT,
             "--configuration", "Release", "--filter", FILTER], env=environment)


if __name__ == "__main__":
    main()
