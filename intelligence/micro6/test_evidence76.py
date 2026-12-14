import unittest
from evidence76 import answer, route


class Evidence(unittest.TestCase):
    def test_direct(self):
        for text in ("A skapte B","B skyldtes A","B ble utløst av A","A førte til B"):
            self.assertEqual(answer([text],"a","b"),("yes",[0]))
            self.assertEqual(answer([text],"b","a"),("unknown",[]))

    def test_negation(self):
        for text in ("B ble ikke forårsaket av A","A utløste ikke B","B skyldtes ikke A"):
            self.assertEqual(answer([text],"a","b"),("no",[0]))
            self.assertEqual(answer([text,"A skapte B"],"a","b"),("conflict",[0,1]))

    def test_chain(self):
        data = ["B skapte C","B utløste A","A skapte B","C førte til D"]
        self.assertEqual(answer(data,"a","d"),("chain",[2,0,3]))
        self.assertEqual(answer(data+["A skapte ikke D"],"a","d")[0],"conflict")
        self.assertEqual(answer(data+["B skapte ikke C"],"a","d")[0],"unknown")

    def test_route(self):
        self.assertEqual(route(["A skapte kanskje B"],"Førte A til B?",self.fail)[0],"unknown")
        self.assertEqual(route([],"Når?",lambda: 42),("model",42))
