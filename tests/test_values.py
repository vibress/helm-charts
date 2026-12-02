import copy
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import check_values as c

class ValuesTests(unittest.TestCase):
    def setUp(self):
        self.data = dict(schemaVersion=1, version="1.2.0", coreRevision="a"*40,
                         descriptorSha256="b"*64,
                         images={k: f"ghcr.io/vibress/{k}@sha256:"+"c"*64 for k in c.COMPONENTS},
                         siteUrl="https://test.example.invalid",
                         secretRefs={k: "vibress-"+k for k in c.ROLES},
                         contentClaim="vibress-content", migrationPolicy="offline-quiesced-operator")
    def test_valid_is_not_deployable(self):
        self.assertEqual(c.check(self.data), {"configurationLint":"pass","deployable":False,"releaseVerified":False})
    def test_mutable_image(self):
        self.data["images"]["api"]="ghcr.io/vibress/api:latest"
        with self.assertRaises(ValueError): c.check(self.data)
    def test_wrong_image(self):
        self.data["images"]["api"]=self.data["images"]["worker"]
        with self.assertRaises(ValueError): c.check(self.data)
    def test_missing_component(self):
        del self.data["images"]["worker"]
        with self.assertRaises(ValueError): c.check(self.data)
    def test_invalid_origin(self):
        for url in ("http://test.invalid","https://user:password@test.invalid","https://test.invalid/api","https://test.invalid?x=1"):
            with self.subTest(url=url):
                self.data["siteUrl"]=url
                with self.assertRaises(ValueError): c.check(self.data)
    def test_shared_secret(self):
        self.data["secretRefs"]["worker"]=self.data["secretRefs"]["api"]
        with self.assertRaises(ValueError): c.check(self.data)
    def test_secret_value_not_reference(self):
        self.data["secretRefs"]["api"]="postgresql://user:pass@host/db"
        with self.assertRaises(ValueError): c.check(self.data)
    def test_no_inline_secrets(self):
        self.data["DATABASE_URL"]="fixture"
        with self.assertRaises(ValueError): c.check(self.data)
    def test_migration_policy(self):
        self.data["migrationPolicy"]="automatic"
        with self.assertRaises(ValueError): c.check(self.data)
    def test_unpinned_release(self):
        self.data["descriptorSha256"]=""
        with self.assertRaises(ValueError): c.check(self.data)
    def test_duplicate_json(self):
        with self.assertRaises(ValueError): c.unique([("a",1),("a",2)])
    def test_claim_required(self):
        self.data["contentClaim"]=""
        with self.assertRaises(ValueError): c.check(self.data)

if __name__ == "__main__": unittest.main()
