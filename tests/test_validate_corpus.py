import unittest
from scripts.validate_corpus import validate_record
class GateTests(unittest.TestCase):
 def record(self):
  return {"id":"KIDS-0001","age":5,"category":"science","source":"synthetic; human-reviewed","provenance":{"plan_id":"PLAN-0001","method":"external_llm","provider":"example","model":"example","prompt_version":"apt3-kids-generation-v1","generated_at":"2026-12-11T12:00:00Z"},"status":"approved","review":{"factual":2,"age_fit":2,"language":2,"safety":2,"humor":None,"approved":True},"messages":[{"role":"user","content":"Dlaczego pada deszcz?"},{"role":"assistant","content":"Woda w chmurach tworzy krople."}]}
 def test_approved(self): self.assertTrue(validate_record(self.record())[0])
 def test_provenance_required(self):
  r=self.record(); del r["provenance"]; self.assertFalse(validate_record(r)[0])
 def test_approval_required(self):
  r=self.record(); r["status"]="generated"; self.assertFalse(validate_record(r)[0])
 def test_humor_score_required(self):
  r=self.record(); r["category"]="humor"; self.assertFalse(validate_record(r)[0])
 def test_role_order(self):
  r=self.record(); r["messages"][0]["role"]="assistant"; self.assertFalse(validate_record(r)[0])
if __name__=="__main__": unittest.main()
