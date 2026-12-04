"""Bounded historical INF research without executing or installing the driver.

Separates active Manufacturer-referenced matching rules from product labels
in Strings sections, which do not establish Plug and Play eligibility.
"""
import argparse
import json
from pathlib import Path
from . import inf
from .package import extracted, digest, match

IDS = tuple(f'PCI\\VEN_1002&DEV_{device}&REV_{revision}'
            for device in ('6860','6861','686C') for revision in ('00','01','02','03','04','06','C0'))


def inspect(source, extractor=None):
    source_hash = digest(source) if source.is_file() else None
    reports, catalogs = [], []
    with extracted(source, extractor, models_only=True) as root:
        for path in sorted(root.rglob('*')):
            if path.is_symlink():
                raise ValueError('symbolic package member')
            if not path.is_file():
                continue
            relative = path.relative_to(root).as_posix()
            if path.suffix.lower() == '.cat':
                catalogs.append({'path':relative,'sha256':digest(path),'trust':'NOT_RUN','membership':'NOT_RUN'})
            elif path.suffix.lower() == '.inf':
                raw = path.read_bytes()
                parsed = inf.inspect(raw)
                groups = inf.sections(raw)
                # Negative model matches must not be contradicted by unreferenced strings.
                labels = [{'section':section,**row} for section,rows in groups.items()
                          for row in rows if '6860' in row['key'].upper() or
                          'MI25' in (row.get('value') or '').upper()]
                reports.append({'path':relative,'sha256':digest(path),**parsed,
                                'native_id_or_product_labels':labels})
    report = {'schema':1,'scope':'STATIC_VERIFIED_INF_SELECTION_ONLY','source_sha256':source_hash,
              'infs':reports,'catalogs':catalogs,'extraction':'INF and CAT only',
              'signature_trust':'NOT_RUN','catalog_binding':'NOT_RUN','driver_initialization':'NOT_RUN'}
    report['matches']={hardware:match(report,hardware) for hardware in IDS}
    report['native_6860_revisions_matched']=[v.rsplit('_',1)[1] for v,rows in report['matches'].items()
                                           if 'DEV_6860&' in v and rows]
    if source_hash is not None and digest(source)!=source_hash:
        raise ValueError('package changed during analysis')
    return report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('package',type=Path)
    p.add_argument('--extractor',type=Path)
    a=p.parse_args()
    try:
        print(json.dumps(inspect(a.package,a.extractor),indent=2))
    except (ValueError,KeyError,TypeError,OSError) as exc:
        p.exit(2,f'Driver research: {exc}\n')


if __name__=='__main__':main()
