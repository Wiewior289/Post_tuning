import unittest
from scripts.export_generation_prompts import build_prompt

PROFILES = {
 "3":{"system_prompt":"Profil 3.","style":"krótko"},
 "4":{"system_prompt":"Profil 4.","style":"prosto"},
 "5":{"system_prompt":"Profil 5.","style":"przykłady"},
 "6":{"system_prompt":"Profil 6.","style":"myślenie"},
 "12":{"system_prompt":"Profil 12.","style":"partnersko"}
}
CARD={"id":"PLAN-0001","age":6,"category":"emotions","topic":"frustracja","task_type":"opowiedz krótką historyjkę","age_guidance":"prosto"}

class PromptTests(unittest.TestCase):
 def test_prompt_has_profile_and_task(self):
  p=build_prompt(CARD,PROFILES)
  self.assertIn("Profil 6.",p)
  self.assertIn("frustracja",p)
 def test_output_contract_preserves_plan_id(self):
  p=build_prompt(CARD,PROFILES)
  self.assertIn('"plan_id":"PLAN-0001"',p)
  self.assertIn('"messages":[',p)
  self.assertIn("3-5 par wypowiedzi",p)
if __name__=="__main__": unittest.main()
