"""Fable-5 GGUF'una (PLE tablosu bilerek cikarilmis) Unsloth Qwen4 PLE tablosunu ekleyip tek dosya yazar.
Kullanim: ple_birlestir.py <ana.gguf> <ple-00002.gguf> <cikti.gguf>
Ana dosyanin tum KV + tensorleri bayt bayt kopyalanir; ple dosyasindan yalniz per_layer_token_embd eklenir.
"""
import sys

import gguf
from gguf.scripts.gguf_new_metadata import get_field_data

ana_yol, ple_yol, cikti = sys.argv[1:4]
ana, ple = gguf.GGUFReader(ana_yol), gguf.GGUFReader(ple_yol)
ek = [t for t in ple.tensors if t.name == "per_layer_token_embd.weight"]
assert len(ek) == 1, "PLE tensoru bulunamadi"
assert not any(t.name == ek[0].name for t in ana.tensors), "ana dosyada PLE zaten var"

arch = get_field_data(ana, gguf.Keys.General.ARCHITECTURE)
w = gguf.GGUFWriter(cikti, arch=arch, endianess=ana.endianess)
hiza = get_field_data(ana, gguf.Keys.General.ALIGNMENT)
if hiza is not None:
    w.data_alignment = hiza
for f in ana.fields.values():
    if f.name == gguf.Keys.General.ARCHITECTURE or f.name.startswith("GGUF.") or f.name.startswith("split."):
        continue
    vt = f.types[0]
    st = f.types[-1] if vt == gguf.GGUFValueType.ARRAY else None
    w.add_key_value(f.name, f.contents(), vt, sub_type=st)
hepsi = list(ana.tensors) + ek
for t in hepsi:
    w.add_tensor_info(t.name, t.data.shape, t.data.dtype, t.data.nbytes, t.tensor_type)
w.write_header_to_file()
w.write_kv_data_to_file()
w.write_ti_data_to_file()
for i, t in enumerate(hepsi):
    w.write_tensor_data(t.data, tensor_endianess=ana.endianess)
    if i % 100 == 0:
        print(f"{i}/{len(hepsi)} {t.name}", flush=True)
w.close()
print("BITTI", cikti, len(hepsi), "tensor")
