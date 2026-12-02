"""只读结构检查。运行：python tools/知识库检查/structure-check.py；依赖 PyYAML。

检查活跃页面的元数据、库内链接、L2 文件清单和提炼去向。
不检查事实真伪，不修改文件，不运行哈希脚本。
"""
from pathlib import Path
import argparse
import re
import sys
import yaml

ROOT = Path(__file__).resolve().parents[2]
LINK = re.compile(r'\[\[([^\]\n]+)\]\]')


def links(text):
    # 文档中的语法演示不是实际链接。
    text = re.sub(r'(?ms)^\s*```.*?^\s*```[^\n]*', '', text)
    text = re.sub(r'`[^`\n]+`', '', text)
    return [m[1].split('|', 1)[0].rstrip('\\').split('#', 1)[0].strip()
            for m in LINK.finditer(text)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--affected', nargs='*', default=[], help='库内文件路径；列出直接引用它的活跃页面，供内容复核')
    args = parser.parse_args()
    all_files = [p for p in ROOT.rglob('*') if p.is_file() and '.git' not in p.parts]
    by_name = {}
    for p in all_files:
        for name in {p.name, p.stem}:
            by_name.setdefault(name, set()).add(p)

    def resolve(target, current):
        if not target:
            return {current}
        bases = [ROOT / target, current.parent / target]
        exact = {p for b in bases for p in (b, Path(str(b) + '.md')) if p.exists()}
        if exact:
            return exact
        return by_name.get(target, set()) if '/' not in target and '\\' not in target else set()

    active = [ROOT / p for p in ['AGENTS.md', 'Gaps and plans.md', 'ledger.md']]
    active += [p for folder in ['wiki', 'output/reuse', 'output/one-off']
               for p in (ROOT / folder).rglob('*.md')]
    errors, count = [], 0
    for p in active:
        text = p.read_text(encoding='utf-8-sig')
        rel = p.relative_to(ROOT).as_posix()
        doc = {}
        if p.name not in ['AGENTS.md', 'ledger.md']:
            match = re.match(r'\A---\s*\n(.*?)\n---(?:\n|$)', text, re.S)
            try:
                doc = yaml.safe_load(match[1]) if match else None
                if not isinstance(doc, dict):
                    raise ValueError('缺少有效 frontmatter')
            except (ValueError, yaml.YAMLError) as exc:
                errors.append(f'{rel}: {exc}')
                doc = {}
            for field in ['type', 'source', 'status', 'updated']:
                if not doc.get(field) or doc.get(field) == '待补':
                    errors.append(f'{rel}: 缺字段或待补 {field}')
            if doc.get('status') not in ['草稿', '稳定', '存疑']:
                errors.append(f'{rel}: status 非法')
            if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', str(doc.get('updated', ''))):
                errors.append(f'{rel}: updated 非日期')
            if doc.get('type') == '经验' and not doc.get('invalid_when'):
                errors.append(f'{rel}: 经验缺 invalid_when')
            if doc.get('type') == '来源摘要' and doc.get('location') not in ['库内', '库外']:
                errors.append(f'{rel}: 来源摘要缺 location')
            source_links = links(str(doc.get('source', '')))
            if not any(resolve(s, p) for s in source_links):
                errors.append(f'{rel}: source 无有效库内链接')
        for target in links(text):
            if target in ['...', '页面', '页面名']:
                continue
            count += 1
            found = resolve(target, p)
            if not found:
                errors.append(f'{rel}: 断链 [[{target}]]')
            elif len(found) > 1:
                errors.append(f'{rel}: 歧义链接 [[{target}]]')
        if rel.startswith('output/reuse/'):
            if doc.get('stage') not in ['进行中', '已提炼', '已结束']:
                errors.append(f'{rel}: stage 非法或缺失')
            if doc.get('stage') == '已提炼':
                section = re.search(r'(?ms)^## 提炼去向\s*\n(.*?)(?=^## |\Z)', text)
                targets = links(section[1]) if section else []
                valid = any(any(q.is_file() and q.is_relative_to(ROOT / 'wiki')
                                and q.name not in ['log.md', 'L1-index.md']
                                and not q.name.startswith('L2-') for q in resolve(t, p))
                            for t in targets)
                if not valid:
                    errors.append(f'{rel}: 已提炼无具体 wiki 去向')
        if p.name.startswith('L2-'):
            section = re.search(r'(?ms)^## 文件清单\s*\n(.*?)(?=^## |\Z)', text)
            listed = {q for target in links(section[1] if section else '') for q in resolve(target, p)}
            subject = p.parent.name
            actual = {q for folder in [p.parent, ROOT / 'output/reuse' / subject,
                                       ROOT / 'output/one-off' / subject]
                      if folder.exists() for q in folder.rglob('*')
                      if q.is_file() and q != p and q.name != '.gitkeep'}
            for q in sorted(actual - listed):
                errors.append(f'{rel}: 清单缺项 {q.relative_to(ROOT).as_posix()}')
            for q in sorted(listed - actual):
                errors.append(f'{rel}: 清单多项 {q.relative_to(ROOT).as_posix()}')
    print(f'活跃 Markdown {len(active)}；语法链接检查 {count}；结构错误 {len(errors)}')
    for error in errors:
        print(error)
    for target in args.affected:
        target_path = (ROOT / target).resolve()
        if not target_path.is_relative_to(ROOT) or not target_path.is_file():
            errors.append(f'依赖复核目标不存在或不在库内：{target}')
            print(errors[-1])
            continue
        dependents = [p.relative_to(ROOT).as_posix() for p in active
                      if p != target_path and any(target_path in resolve(t, p)
                          for t in links(p.read_text(encoding='utf-8-sig')))]
        print(f'直接依赖（待内容复核，不自动改写）：{target}')
        for dependent in dependents:
            print(f'  {dependent}')
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main())
