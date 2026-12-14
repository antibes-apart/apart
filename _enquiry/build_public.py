"""Check static commerce markup and build a dry-run Pages artifact."""
import argparse
from pathlib import Path
import re
from textwrap import indent

from presentation import FORM_SLOT, render_cta, render_fallback_links, render_live_forms
from site_contract import PUBLIC_FILES, ROOT


def sync_block(page, name, markup, *, write):
    path = ROOT / page
    source = path.read_bytes().decode('utf-8')
    newline = '\r\n' if '\r\n' in source else '\n'
    pattern = re.compile(
        rf'^([ ]*)<!-- {name}:start -->\r?\n.*?^\1<!-- {name}:end -->',
        re.MULTILINE | re.DOTALL,
    )

    def replace(match):
        padding = match[1]
        return newline.join((f'{padding}<!-- {name}:start -->',
                              indent(markup, padding).replace('\n', newline),
                              f'{padding}<!-- {name}:end -->'))

    updated, count = pattern.subn(replace, source)
    if count != 1:
        raise ValueError(f'{page} needs exactly one {name} block')
    if updated != source:
        if not write:
            raise ValueError(f'{page} is stale. Run python3 _enquiry/build_public.py --sync.')
        path.write_bytes(updated.encode('utf-8'))


def sync_pages(*, write):
    sync_block('index.html', 'enquiry-cta', render_cta('home'), write=write)
    sync_block('about.html', 'enquiry-cta', render_cta('guide'), write=write)
    sync_block('contact.html', 'enquiry-fallback', render_fallback_links(), write=write)


def build_public(output, *, enable_enquiry=False):
    sync_pages(write=False)
    files = {}
    names = (*PUBLIC_FILES, "scripts/enquiry.js") if enable_enquiry else PUBLIC_FILES
    for name in names:
        source = ROOT / name
        if source.resolve() != source or not source.is_file():
            raise ValueError(f'Expected a regular public source file: {name}')
        files[name] = source.read_bytes()
    contact = files['contact.html']
    slot = FORM_SLOT.encode()
    if contact.count(slot) != 1:
        raise ValueError('Contact source must have one enquiry form slot')
    files['contact.html'] = contact.replace(slot, render_live_forms().encode() if enable_enquiry else b'')

    # A fresh directory prevents files from earlier builds entering the artifact.
    output.mkdir()
    for name, content in files.items():
        target = output / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    operation = parser.add_mutually_exclusive_group(required=True)
    operation.add_argument('--sync', action='store_true', help='Regenerate checked-in commerce markup')
    operation.add_argument('--check', action='store_true', help='Check generated markup without writing')
    operation.add_argument('--output', type=Path, help='Build into a new directory')
    parser.add_argument('--enable-enquiry', action='store_true', help='Include the production enquiry form')
    args = parser.parse_args()
    if args.enable_enquiry and not args.output:
        parser.error('--enable-enquiry requires --output')
    if args.output:
        build_public(args.output, enable_enquiry=args.enable_enquiry)
    else:
        sync_pages(write=args.sync)


if __name__ == '__main__':
    main()
