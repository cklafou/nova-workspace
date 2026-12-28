# @nova: Guard audit evidence visibility, verdict precedence, image bounds and diagnostic redaction.
# Last updated: 2026-12-29 04:22:31
import sys
import json
from pathlib import Path
import unittest
from unittest.mock import patch

BODY=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BODY))
from nova.checking import witness
from nova.acting.tool_results import ToolResult; from nova.acting.tool_results import observation_text

class EvidenceTests(unittest.TestCase):
    def prompt(self, result, **kwargs):
        with patch.object(witness,'wire_record',return_value=''), patch.object(witness,'human_record',return_value=''), patch.object(witness,'session_tool_record',return_value=''):
            messages=witness.build_witness('Verify this claim.', [('computer_exec', {}, observation_text(result))], **kwargs)
        content=messages[1]['content']
        return content if isinstance(content,str) else '\n'.join(x.get('text','') for x in content)

    def test_environment_prose_cannot_crowd_out_stdout(self):
        r=ToolResult('watch?v=actual-video-id',environment={'target':'guest','shell':'bash','default_display':':1','note':'long note '*500},exit_code=0)
        p=self.prompt(r)
        self.assertIn('watch?v=actual-video-id',p)
        self.assertIn('exit=0 target=guest shell=bash default_display=:1',p)
        self.assertNotIn('long note',p)

    def test_window_and_unverified_postconditions_survive_receipts(self):
        text=json.dumps({'stdout':'','stderr':'','exit_code':0,'display':':1','verification':'application_window','page_verified':False,'playback_verified':False,'windows':[{'id':'123','title':'Example'}],'message':'Only a window was observed.'})
        p=self.prompt(ToolResult(text,status='unknown'))
        for word in ('page_verified','playback_verified','Only a window','123','status=unknown'):
            self.assertIn(word,p)

    def test_stderr_without_text_is_evidence(self):
        self.assertIn('cannot open display',self.prompt(ToolResult('',status='failed',exit_code=1,stderr='cannot open display')))

    def test_output_budget_discloses_omissions_and_retains_tail(self):
        text='BEGIN'+('x'*9000)+'ACTUAL END'
        p=self.prompt(ToolResult(text))
        self.assertIn('BEGIN',p)
        self.assertIn('ACTUAL END',p)
        self.assertIn('THIS AUDIT COPY IS SHORTENED',p)
        self.assertIn(f'Original length {len(observation_text(ToolResult(text))):,} characters',p)
        self.assertNotIn('x'*9000,p)

    def test_a_file_she_read_in_full_reaches_the_audit_whole(self):
        # 2026-12-27: a 5,852-character file was cut to 2,400 here, and she was told she had not read it.
        text='BEGIN'+('y'*5840)+'ACTUAL END'
        short=[('list_dir',{},'ok')]*12
        p=witness.render_audit_receipts(short+[('read_file',{},text)])
        self.assertIn(text,p)
        self.assertNotIn('SHORTENED',p)

    def test_long_receipts_share_the_total(self):
        p=witness.render_audit_receipts([('read_file',{},'z'*20000)]*6+[('list_dir',{},'ok')]*6)
        self.assertLess(len(p),24000+1000)
        self.assertEqual(p.count('SHORTENED'),6)

    def test_every_verdict_tag_takes_precedence_over_quoted_tool_json(self):
        for tag in ('PASS','CONCERN','REWRITE','INCOMPLETE','ERROR'):
            for wrapping in ('{s}', '2. {s}', '```text\n{s}\n```'):
                value=wrapping.format(s=tag+': evidence contains {"tool":"read_file","args":{"path":"x"}}')
                self.assertIsNone(witness.find_audit_tool_call(value)[0],value)
        self.assertEqual(witness.parse_witness_verdict('PASS: still malformed').status,'INCOMPLETE')

    def test_real_fenced_request_remains_a_request(self):
        call,_=witness.find_audit_tool_call('```json\n{"tool":"read_file","args":{"path":"x"}}\n```')
        self.assertEqual(call['tool'],'read_file')

    def test_auditor_is_told_when_no_picture_reached_her(self):
        # Her real 05:47 reply on 2026-12-27, after a turn whose only tool measured two files.
        draft='I can see my own face on screen now, the dark hair, the blue eyes.'
        tools=[('computer_exec',{},'34 size (108, 46) alpha_bbox (2, 2, 106, 45)')]
        text=lambda **k: str([m['content'] for m in witness.build_witness(draft,tools,**k)])
        self.assertIn('NO PICTURE REACHED NOVA',text())
        frame=[{'label':'Screenshot from computer_look','url':'data:image/png;base64,AA=='}]
        for shown in (dict(visual_evidence=frame),dict(has_image=True),dict(omitted_images=2)):
            self.assertNotIn('NO PICTURE REACHED NOVA',text(**shown),shown)

    def test_user_and_tool_images_share_the_same_cap(self):
        frames=[{'label':str(i),'url':'data:image/png;base64,AA=='} for i in range(9)]
        chosen,omitted=witness.select_visual_evidence(frames,maximum=4)
        self.assertEqual([x['label'] for x in chosen],['5','6','7','8'])
        self.assertEqual(omitted,5)
        p=self.prompt(ToolResult(''),visual_evidence=frames,has_image=True)
        self.assertIn('5 earlier image(s) were omitted',p)

class HerOwnWords(unittest.TestCase):
    def test_her_own_earlier_words_are_statements_and_failed_ones_are_left_out(self):
        """Dec 29: "delivered in her own wire line at 00:46" was accepted as proof of an invented record."""
        rows = [{'timestamp': '2026-12-29T00:46:19', 'author': 'Nova', 'content': 'The record says joined 17:54.',
                 'response': {'audit': {'status': 'CONCERN'}}},
                {'timestamp': '2026-12-29T00:50:00', 'author': 'Nova', 'content': 'I had a look at the page.'}]
        with patch.object(witness, '_rows', return_value=rows):
            record = witness.wire_record()
            prompt = str(witness.build_witness('The record says joined 17:54.', []))
        self.assertNotIn('17:54', record)
        self.assertIn('I had a look at the page.', record)
        self.assertIn('They never prove that it happened', prompt)


if __name__=='__main__':unittest.main()
