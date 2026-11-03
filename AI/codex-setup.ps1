$dir = Split-Path -Parent $PSScriptRoot
$projectPath = $dir
while ($dir) {
 $setup = Join-Path $dir '_tools\Use-Project.ps1'
 if (Test-Path -LiteralPath $setup -PathType Leaf) { . $setup -ProjectPath $projectPath; return }
 $parent = Split-Path -Parent $dir
 if ($parent -eq $dir) { break }
 $dir = $parent
}
throw 'Không tìm thấy _tools\Use-Project.ps1 trong các thư mục cha.'
