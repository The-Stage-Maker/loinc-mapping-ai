"""Phase4A compatibility imports; application core retains the same default four-cell scope."""
from src.ooxml import (MAIN,REL,OFFICE,TITLES,MAX_PACKAGE,MAX_PART,ProbeError,Package,Node,
    parse_xml,children,one,safe_name,resolve,relationship_part,inspect_package,encode_text,decode_text,lexical_name,apply_probe,verify_probe)
