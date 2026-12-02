"""在临时目录验证哈希脚本的失败分支，不接触真实 raw。"""
from pathlib import Path
import os
import stat
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]


def main():
    with tempfile.TemporaryDirectory(prefix='vault-hash-test-') as temp:
        vault = Path(temp)
        for folder in ['资料', '复盘']:
            (vault / 'raw' / folder).mkdir(parents=True)
            (vault / 'raw' / folder / 'a.txt').write_text('baseline', encoding='utf-8')

        def run(script, folder, manifest):
            env = dict(os.environ)
            # Python 子进程不会像 pwsh 启动 powershell 时自动清理版本不同的模块路径。
            env['PSModulePath'] = str(Path(os.environ['SystemRoot']) / 'System32/WindowsPowerShell/v1.0/Modules')
            result = subprocess.run(
                ['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
                 str(ROOT / 'tools/哈希校对' / script), '-Vault', str(vault),
                 '-EvidenceFolder', folder, '-Manifest', str(manifest)],
                capture_output=True, env=env)
            return result.returncode

        checks = 0
        for folder in ['资料', '复盘']:
            manifest = vault / (folder + '.csv')
            original = vault / 'raw' / folder / 'a.txt'
            assert run('raw-register.ps1', folder, manifest) == 0
            assert run('raw-verify.ps1', folder, manifest) == 0
            checks += 2
            original.chmod(stat.S_IWRITE | stat.S_IREAD)
            assert run('raw-verify.ps1', folder, manifest) != 0  # 未设只读
            checks += 1
            original.write_text('changed', encoding='utf-8')
            before = manifest.read_bytes()
            assert run('raw-register.ps1', folder, manifest) != 0
            assert manifest.read_bytes() == before  # 不静默接受已变原件
            assert run('raw-verify.ps1', folder, manifest) != 0
            checks += 3
            original.chmod(stat.S_IWRITE | stat.S_IREAD)
            original.unlink()
            assert run('raw-verify.ps1', folder, manifest) != 0  # 缺失
            checks += 1
            original.write_text('baseline', encoding='utf-8')
            assert run('raw-register.ps1', folder, manifest) == 0
            extra = original.with_name('new.txt')
            extra.write_text('new', encoding='utf-8')
            assert run('raw-verify.ps1', folder, manifest) != 0  # 未登记
            checks += 2
            # 空清单也不能掩盖磁盘上未登记文件。
            empty = vault / (folder + '-empty.csv')
            empty.write_text('相对路径,SHA-256,登记日期\n', encoding='utf-8-sig')
            assert run('raw-verify.ps1', folder, empty) != 0
            checks += 1
        for current, _, files in os.walk(vault):
            for filename in files:
                Path(current, filename).chmod(stat.S_IWRITE | stat.S_IREAD)
        print(f'哈希脚本隔离断言 {checks} 项通过；真实 raw 未参与测试。')


if __name__ == '__main__':
    main()
