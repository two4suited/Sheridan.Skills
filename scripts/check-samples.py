#!/usr/bin/env python3
"""Builds the code samples in the skills against the current packages.

A sample is checked when the line before its fence is `<!-- sample: KIND -->`. Kinds:

  apphost            a whole AppHost Program.cs
  apphost-fragment   AppHost code that uses `builder` and the resource group `rg`
  test               a whole test file of a project that references the AppHost
  test-fragment      statements inside a test, after the app has started (`app`, `ct`)
  test-setup         statements before `BuildAsync` in a test (`ct`)
  tspconfig, tsp     the TypeSpec project of the typespec-aspnet skill
  workflow           a whole GitHub Actions workflow, checked with actionlint

Needs the .NET 11 SDK and, for the TypeSpec and workflow samples, npm and actionlint. A missing tool fails the
check; --only runs some of the groups (dotnet, typespec, workflow).
"""
import argparse
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
MARKED = re.compile(r"^<!-- sample: (\S+) -->\n```\w*\n(.*?)^```$", re.M | re.S)
GROUPS = {
    "dotnet": ("apphost", "apphost-fragment", "test", "test-fragment", "test-setup"),
    "typespec": ("tspconfig", "tsp"),
    "workflow": ("workflow",),
}
# Aspire is pinned as the templates pin it. The Sheridan packages are the newest release.
ASPIRE = "17.0.2"
PULUMI = [
    "Sheridan.Aspire.Pulumi",
    "Sheridan.Aspire.Pulumi.Azure.AppContainers",
    "Sheridan.Aspire.Pulumi.Azure.CosmosDB",
    "Sheridan.Aspire.Pulumi.Azure.KeyVault",
    "Sheridan.Aspire.Pulumi.Entra",
]


def samples():
    found = []
    for path in sorted([*ROOT.glob("skills/*/SKILL.md"), *ROOT.glob("plugins/*/skills/*/SKILL.md")]):
        text = path.read_text(encoding="utf-8")
        blocks = MARKED.findall(text)
        if len(blocks) != len(re.findall(r"^<!-- sample:", text, re.M)):
            sys.exit(f"{path.relative_to(ROOT)}: a sample marker has no code fence on the next line")
        found += [(path.parent.name, kind, code) for kind, code in blocks]
    return found


def split_usings(code):
    """Separates `using X;` directives, which have to stay at the top of a file, from the rest."""
    directive = re.compile(r"^using (static )?[\w.]+;.*$")
    lines = code.splitlines()
    return [l for l in lines if directive.match(l)], "\n".join(l for l in lines if not directive.match(l))


def project(folder, packages, references=(), properties=""):
    folder.mkdir(parents=True)
    items = "".join(f'<PackageReference Include="{name}" Version="{version}" />' for name, version in packages)
    items += "".join(f'<ProjectReference Include="{path}" />' for path in references)
    (folder / f"{folder.name}.csproj").write_text(
        '<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net11.0</TargetFramework>'
        "<ImplicitUsings>enable</ImplicitUsings><Nullable>enable</Nullable>"
        f"<IsPackable>false</IsPackable>{properties}</PropertyGroup><ItemGroup>{items}</ItemGroup></Project>\n"
    )
    return folder


def run(command, folder, label):
    print(f"--- {label}", flush=True)
    if subprocess.run(command, cwd=folder).returncode:
        print(f"FAILED: {label}", file=sys.stderr)
        return False
    return True


def check_dotnet(found, work):
    apphost_packages = [("Aspire.Hosting.AppHost", ASPIRE), ("Aspire.Hosting.Dotnet", ASPIRE)]
    # Aspire.Hosting's own YamlDotNet has a known vulnerability, as the templates note.
    apphost_packages += [("YamlDotNet", "18.1.2")] + [(name, "*") for name in PULUMI]
    ok = True
    for number, (skill, kind, code) in enumerate(s for s in found if s[1].startswith("apphost")):
        folder = project(work / f"AppHost{number}", apphost_packages, properties="<OutputType>Exe</OutputType>")
        if kind == "apphost-fragment":
            usings, body = split_usings(code)
            body = "var (builder, rg) = Sample.Start(args);\n" + body + "\n"
            code = "\n".join(usings) + "\n" + body
            (folder / "Sample.cs").write_text(
                "using Sheridan.Aspire.Pulumi;\nusing Sheridan.Aspire.Pulumi.Azure.Base;\n"
                "static class Sample\n{\n"
                "    public static (IDistributedApplicationBuilder, IResourceBuilder<PulumiAzureResourceGroupResource>) Start(string[] args)\n"
                "    {\n        var builder = DistributedApplication.CreateBuilder(args);\n"
                '        builder.AddPulumiStack("sample");\n'
                '        return (builder, builder.AddPulumiAzureResourceGroup("shared"));\n    }\n}\n'
            )
        (folder / "Program.cs").write_text(code + "\n")
        ok &= run(["dotnet", "build", "-warnaserror", "--nologo", "-v", "q"], folder, f"{skill}: {kind} {number}")

    tests = [s for s in found if s[1].startswith("test")]
    if tests:
        apphost = project(work / "MyApp.AppHost", [("Aspire.Hosting.AppHost", ASPIRE), ("YamlDotNet", "18.1.2")],
                          properties="<OutputType>Exe</OutputType>")
        (apphost / "Program.cs").write_text("DistributedApplication.CreateBuilder(args).Build().Run();\n")
        folder = project(
            work / "MyApp.Tests",
            [("Aspire.Hosting.Testing", ASPIRE), ("xunit.v3", "*"), ("Microsoft.Playwright", "*"),
             ("Microsoft.Extensions.Http.Resilience", "*"), ("YamlDotNet", "18.1.2")],
            references=["../MyApp.AppHost/MyApp.AppHost.csproj"],
            properties="<OutputType>Exe</OutputType>",
        )
        (folder / "Usings.cs").write_text("global using Xunit;\n")
        for number, (skill, kind, code) in enumerate(tests):
            if kind != "test":
                usings, body = split_usings(code)
                if kind == "test-fragment":
                    parameters = "Aspire.Hosting.DistributedApplication app, CancellationToken ct"
                else:
                    parameters = "CancellationToken ct"
                # A fragment belongs to the core test file, which has this.
                usings.append("using Aspire.Hosting.Testing;")
                code = "\n".join(dict.fromkeys(usings)) + (
                    f"\nstatic class Fragment{number}\n{{\n    static async Task Run({parameters})\n    {{\n{body}\n    }}\n}}"
                )
            (folder / f"Sample{number}.cs").write_text(code + "\n")
        ok &= run(["dotnet", "build", "-warnaserror", "--nologo", "-v", "q"], folder, "test samples")
    return ok


def check_typespec(found, work):
    skill = (ROOT / "plugins/sheridan-aspire/skills/typespec-aspnet/SKILL.md").read_text(encoding="utf-8")
    install = re.search(r"^npm install .*$", skill, re.M).group(0)
    code = {kind: code for _, kind, code in found}
    folder = work / "typespec"
    folder.mkdir()
    (folder / "tspconfig.yaml").write_text(code["tspconfig"])
    (folder / "main.tsp").write_text(code["tsp"])
    if not run(["bash", "-c", f"npm init -y >/dev/null && {install} && npx tsp compile ."], folder, "typespec compile"):
        return False
    hosts = list(folder.glob("server/**/*.Api.csproj"))
    if len(hosts) != 1:
        print(f"FAILED: expected one host project under server/, found {len(hosts)}", file=sys.stderr)
        return False
    return run(["dotnet", "build", "--nologo", "-v", "q"], hosts[0].parent, "typespec build")


def check_workflows(found, work):
    ok = True
    for number, (skill, _, code) in enumerate(s for s in found if s[1] == "workflow"):
        path = work / f"workflow{number}.yml"
        path.write_text(code)
        ok &= run(["actionlint", str(path)], work, f"{skill}: workflow")
    return ok


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--only", action="append", choices=GROUPS, help="run only this group (can be repeated)")
    parser.add_argument("--markers", action="store_true", help="only check that the markers are in place")
    arguments = parser.parse_args()
    wanted = arguments.only or list(GROUPS)
    found = samples()
    missing = [kind for group in GROUPS.values() for kind in group if not any(s[1] == kind for s in found)]
    unknown = [s[1] for s in found if not any(s[1] in group for group in GROUPS.values())]
    if missing or unknown:
        sys.exit(f"sample markers missing: {missing}, unknown: {unknown}")
    if arguments.markers:
        return
    tools = {"dotnet": ["dotnet"], "typespec": ["npm", "dotnet"], "workflow": ["actionlint"]}
    absent = sorted({tool for group in wanted for tool in tools[group] if not shutil.which(tool)})
    if absent:
        sys.exit(f"not on the PATH: {', '.join(absent)}")

    with tempfile.TemporaryDirectory() as temp:
        work = pathlib.Path(temp)
        checks = {"dotnet": check_dotnet, "typespec": check_typespec, "workflow": check_workflows}
        results = [checks[group](found, work) for group in wanted]
    print("All samples build." if all(results) else "Some samples failed.")
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    main()
