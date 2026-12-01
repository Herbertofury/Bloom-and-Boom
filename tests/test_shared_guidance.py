"""Repository routing/snapshot acceptance, not agent-behavior or gameplay proof."""
import hashlib
import json
import re
import time
from urllib.error import HTTPError, URLError
from urllib.request import urlopen
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
CANONICAL = 'https://github.com/Herbertofury/Athena'
RAW = 'https://raw.githubusercontent.com/Herbertofury'
REVIEWED_ROUTER_COMMIT = '923884128a814610c13b61d87f1f3da4ee99e895'
REVIEWED_ROUTER_DIGEST = '2918c05fad499c1813c9b697bbf5e4defae4c9aa9dad099dceddd97709b132ae'
MAX_REFERENCE = 32768

def read_reference(url):
 for delay in (0, 1, 3):
  if delay: time.sleep(delay)
  try:
   with urlopen(url, timeout=8) as response:
    if response.geturl() != url: raise ValueError('Unexpected reference redirect')
    blob=response.read(MAX_REFERENCE+1)
    if len(blob)>MAX_REFERENCE: raise ValueError('Reference exceeds size limit')
    return blob
  except HTTPError as e:
   if e.code not in (429,500,502,503,504) or delay==3: raise
  except (URLError,TimeoutError):
   if delay==3: raise

class SharedGuidanceTests(unittest.TestCase):
 def test_all_original_nonrouter_files_preserved(self):
  expected=json.loads((ROOT/'tests/guidance-preserved-files.json').read_text(encoding='utf-8'))
  self.assertEqual(len(expected),32)
  for path,digest in expected.items():
   with self.subTest(path=path):self.assertEqual(sha((ROOT/path).read_bytes()),digest)
 def test_exact_reviewed_router(self):
  original=read_reference(f'{RAW}/Bloom-and-Boom/{REVIEWED_ROUTER_COMMIT}/AGENTS.md')
  self.assertEqual(sha(original),REVIEWED_ROUTER_DIGEST)
  old=(ROOT/'AGENTS.md').read_text(encoding='utf-8')
  lines=iter(old.splitlines())
  for idx,line in enumerate(original.decode('utf-8').splitlines(),1):
   if line.strip():
    self.assertTrue(any(current==line for current in lines),f'Reviewed routing removed or reordered at line {idx}')
  self.assertIn('Read `.agents/athena/AGENTS-adapter.md`',old)
  self.assertIn('0131c820ba311459b6f197965b8cc074512ded1a/guidance/PRODUCT_INVARIANTS.md',old)
  self.assertNotIn('.agents/foundry/',old)
  self.assertIn('Forge 47.4.23, Java 17',old)
  self.assertIn('Do not modify Enderloom/AoA',old)
 def test_pinned_athena_snapshots_complete(self):
  lock=json.loads((ROOT/'.athena/governance-lock.json').read_text(encoding='utf-8'))
  self.assertEqual(lock['sourceRepository'],CANONICAL)
  self.assertIs(lock['sourceWorkingTreeDirty'],False)
  self.assertRegex(lock['sourceCommit'], r'\A[0-9a-f]{40}\Z')
  self.assertEqual(lock['schemaVersion'],1)
  self.assertEqual(lock['digestFormat'],'sha256-utf8-lf')
  canonical=json.loads(read_reference(f"{RAW}/Athena/{lock['sourceCommit']}/guidance/registry/repository-governance.json"))
  for key in ('schemaVersion','digestFormat','sourceRepository','version'):
   self.assertEqual(lock[key],canonical[key])
  self.assertRegex(canonical['version'],r'\A[0-9]+\.[0-9]+\.[0-9]+\Z')
  expected={}
  self.assertTrue(canonical['files'])
  for name,digest in canonical['files'].items():
   if name=='templates/AGENTS.repository.md': name='AGENTS-adapter.md'
   else: self.assertRegex(name,r'\A[A-Z][A-Z0-9_]*\.md\Z')
   self.assertRegex(digest,r'\A[0-9a-f]{64}\Z')
   expected['.agents/athena/'+name]=digest
  self.assertEqual(lock['files'],expected)
  for path,digest in expected.items():
   file=ROOT/path
   self.assertFalse(any(p.is_symlink() for p in (file,*file.parents) if ROOT in p.parents))
   self.assertEqual(sha(file.read_text(encoding='utf-8').encode()),digest)
  self.assertEqual((ROOT/'CLAUDE.md').read_text(encoding='utf-8'),'@AGENTS.md\n')
  self.assertTrue((ROOT/'.agents/skills/bloom-native-fidelity/SKILL.md').is_file())
if __name__=='__main__':unittest.main()
