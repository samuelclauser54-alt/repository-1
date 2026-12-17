import json
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch
import publish as p

class Schedule(unittest.TestCase):
    def test_export_rule(self):
        for key in p.LEGACY:
            self.assertTrue(p.allowed_export(dict(id=key, video=key+".mp4")))
        self.assertFalse(p.allowed_export(dict(id="flight-rescue",video="other.mp4")))
        self.assertFalse(p.allowed_export(dict(id="new",video="new.mp4")))
        self.assertFalse(p.allowed_export(dict(id="new",video="new.mp4",renderer="manim")))
        self.assertTrue(p.allowed_export(dict(id="new",video="new.mp4",renderer="remotion")))

    def test_schedule(self):
        now=datetime.now(p.CHI).replace(hour=13,minute=30)
        class Clock(datetime):
            @classmethod
            def now(cls,tz=None):
                return now.astimezone(tz)
        with tempfile.TemporaryDirectory() as tmp, patch.multiple(p,SCHEDULED=True,DRY=True,datetime=Clock,QUEUE=tmp+"/q",ROOT=tmp), patch.dict(p.os.environ,{"GITHUB_TOKEN":"","MEDIA_BASE_URL":"https://example.org"}), patch.object(p,"refresh_token",return_value=None), patch.object(p,"check_caption") as check:
            Path(tmp,"captions").mkdir()
            Path(tmp,"captions","test.txt").write_text("test")
            for last,count,delay,expected in [(3,1,0,True),(3,p.DAILY_CAP,0,False),(1,1,0,False),(24,1,1,False),(24,1,0,True)]:
                check.reset_mock()
                Path(p.QUEUE).write_text(json.dumps([
                    *[dict(status="posted",posted_at=(now-timedelta(hours=last)).isoformat())]*count,
                    dict(status="queued",id="old",video="old.mp4"),
                    dict(status="queued",renderer="remotion",id="test",video="test.mp4",not_before=(now+timedelta(hours=delay)).isoformat())]))
                p.main()
                self.assertEqual(check.called,expected)

if __name__=="__main__": unittest.main()
