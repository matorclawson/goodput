import contextlib
import io
import json
import subprocess
import sys
import os
import http.client
import tempfile
import threading
import unittest
from unittest import mock
from urllib.parse import urlsplit
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import bench
import goodput
import compare
import matched
import report
import setup_probe
from adapters import CHALLENGERS, enroute, gitbutler, jj, oak, pijul, sapling, git_http
from queue_run import replay, storage, POLICIES
from vcs import BACKENDS, VENUE_CLASSES, backend, git, one_venue, opened
from workload import fixture, verify

# A challenger is tested only where its program is installed.
OPTIONAL = {"git-http": git_http, "jj": jj, "pijul": pijul, "sapling": sapling, "gitbutler": gitbutler, "oak": oak,
            "enroute": enroute}
INSTALLED = [name for name in BACKENDS if name not in OPTIONAL or OPTIONAL[name].executable()]
HTTP = "git-http" in INSTALLED


class BackendContract(unittest.TestCase):
    def test_unimplemented_challengers_cannot_be_measured(self):
        self.assertEqual(sorted(CHALLENGERS), [])
        for name in CHALLENGERS:
            with self.subTest(engine=name), tempfile.TemporaryDirectory() as tmp:
                self.assertNotIn(name, BACKENDS)
                self.assertFalse(CHALLENGERS[name].CAPABILITIES["implemented"])
                with self.assertRaises(NotImplementedError):
                    backend(name,Path(tmp),"pooled")

    def test_publication_and_recovery(self):
        for engine in INSTALLED:
            with self.subTest(engine=engine), tempfile.TemporaryDirectory() as tmp, \
                    opened(engine,Path(tmp),"pooled") as v:
                v.init_repo()
                (v.main/"file").write_text("base\n")
                base = v.snapshot()
                left,right = [v.create_workspace(i) for i in range(2)]
                (left/"file").write_text("left\n")
                self.assertEqual((right/"file").read_text(),"base\n")
                a = v.commit(left,"left")
                (right/"file").write_text("right\n")
                b = v.commit(right,"right")
                if getattr(v,"max_group",None)==1:
                    with self.assertRaises(NotImplementedError):
                        v.assemble(base,[(left,a),(right,b)])
                else:
                    self.assertFalse(v.assemble(base,[(left,a),(right,b)]))
                self.assertTrue(v.assemble(base,[(left,a)]))
                self.assertEqual((v.main/"file").read_text(),"left\n")
                tree = v.tree(left)
                with self.assertRaises(RuntimeError):
                    v.publish(left,a,base,v.tree(right))
                self.assertTrue(v.publish(left,a,base,tree))
                self.assertFalse(v.publish(right,b,base,v.tree(right)))
                v.audit(a,tree)
                self.assertEqual((v.main/"file").read_text(),"left\n")
                self.assertFalse(v.assemble(a,[(right,b)]))

    def repository(self, engine):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        v = backend(engine,Path(tmp.name),"pooled")
        self.addCleanup(getattr(v,"close",lambda: None))  # runs before the root is removed
        v.init_repo()
        (v.main/"file").write_text("base\n")
        return v, v.snapshot()

    def candidate(self, v, wid, name, text):
        ws = v.create_workspace(wid)
        (ws/name).write_text(text)
        return ws, v.commit(ws,name), v.tree(ws)

    def test_uncommitted_changes_cannot_be_verified(self):
        for engine in INSTALLED:
            for name in ("file","untracked"):
                with self.subTest(engine=engine, name=name):
                    v,_ = self.repository(engine)
                    ws = v.create_workspace(0)
                    (ws/name).write_text("dirty\n")
                    with self.assertRaises(RuntimeError):
                        v.tree(ws)

    def test_competing_publications_advance_main_once(self):
        for engine in INSTALLED:
            with self.subTest(engine=engine):
                v,base = self.repository(engine)
                rivals = [self.candidate(v,i,"file",f"rival {i}\n") for i in range(4)]
                start = threading.Barrier(len(rivals),timeout=60)

                def publish(rival):
                    ws,revision,tree = rival
                    start.wait()
                    return v.publish(ws,revision,base,tree)

                with ThreadPoolExecutor(len(rivals)) as pool:
                    won = list(pool.map(publish,rivals))
                self.assertEqual(sum(won),1)
                _,revision,tree = rivals[won.index(True)]
                v.audit(revision,tree)

    def test_audit_rejects_a_main_that_moved_or_differs(self):
        for engine in INSTALLED:
            with self.subTest(engine=engine):
                v,base = self.repository(engine)
                base_tree = v.tree(v.main)
                ws,revision,tree = self.candidate(v,0,"file","next\n")
                self.assertTrue(v.publish(ws,revision,base,tree))
                for head,expected in ((base,base_tree),(revision,base_tree)):
                    with self.assertRaises(RuntimeError):
                        v.audit(head,expected)

    def test_backends_reach_the_same_tasks_and_bytes(self):
        """The same proposals in the same order, without the runner's timing."""
        for kind,conflict_mode in (("independent","none"),("independent","textual"),("independent","semantic")):
            results = {}
            for engine in INSTALLED:
                with tempfile.TemporaryDirectory() as tmp, opened(engine,Path(tmp),"pooled") as v:
                    v.init_repo()
                    tasks = fixture(v.main,kind,6,1,conflict_mode,.0 if conflict_mode=="none" else .5)
                    head = v.snapshot()
                    proposals = []
                    for i,(name,value) in enumerate(tasks):
                        ws = v.create_workspace(i)
                        with (ws/name).open("a") as f:
                            f.write(value+"\n")
                        proposals.append((ws,v.commit(ws,f"task-{i}")))
                    landed, published = [], v.tree(v.main)
                    for i,proposal in enumerate(proposals):
                        if not v.assemble(head,[proposal]):
                            continue
                        revision = v.commit(v.main,f"land-{i}")
                        tree = v.tree(v.main)
                        if verify(v.main,[tasks[j] for j in landed+[i]])!="ok":
                            continue
                        self.assertTrue(v.publish(v.main,revision,head,tree))
                        head, published = revision, tree
                        landed.append(i)
                    v.audit(head,published)
                    files = {p.name:p.read_bytes() for p in v.main.iterdir()
                             if p.is_file() and p.name != ".git"}  # a linked worktree has a .git file
                    results[engine] = (landed,files)
            with self.subTest(conflict_mode=conflict_mode):
                self.assertEqual(len(results["git"][0]),6 if conflict_mode=="none" else 3)
                for engine,result in results.items():
                    self.assertEqual(result,results["git"],engine)

    def test_project_folders_are_not_counted_as_metadata(self):
        def blocks(*names):
            return sum((root/n).lstat().st_blocks*512 for n in names)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("main/store/data","main/parents/data","store/data"):
                (root/name).parent.mkdir(parents=True,exist_ok=True)
                (root/name).write_bytes(b"x"*4096)
            self.assertEqual(storage(root),dict(
                metadata=blocks("store","store/data"), caches=0,
                files=blocks("main","main/store","main/store/data","main/parents","main/parents/data")))

    @unittest.skipUnless(HTTP,"needs Git's http transport")
    def test_git_http_server_repository_is_counted_as_metadata(self):
        with tempfile.TemporaryDirectory() as tmp, opened("git-http",Path(tmp),"pooled") as v:
            v.init_repo()
            (v.main/"file").write_bytes(b"x"*4096)
            before = storage(Path(tmp))
            v.snapshot()  # pushes to the server
            self.assertGreater(storage(Path(tmp))["metadata"],before["metadata"])
            self.assertEqual(storage(Path(tmp))["files"],before["files"])

    def test_every_backend_declares_a_venue_class(self):
        for engine, cls in BACKENDS.items():
            with self.subTest(engine=engine):
                self.assertIn(cls.__dict__.get("venue_class"), VENUE_CLASSES)

    def test_aggregation_refuses_unknown_and_mixed_venue_classes(self):
        class Forge:
            venue_class = "local_forge"
        git = dict(engine="git",venue_class="local_vcs")
        forge = dict(engine="forge",venue_class="local_forge")
        with mock.patch.dict(BACKENDS,{"forge":Forge}):
            one_venue([git,dict(engine="git"),dict(backend="git"),{}])  # legacy rows
            one_venue([forge,dict(engine="forge")])
            for rows in ([git,forge], [git,dict(engine="forge")], [{},forge],
                         [dict(git,venue_class="remote_forge")], [dict(engine="nope")],
                         [dict(venue_class="local_vcs")]):
                with self.subTest(rows=rows):
                    for check in (one_venue, matched.summary,
                                  lambda r: list(report.flatten(r))):
                        self.assertRaisesRegex(ValueError,"venue class",check,rows)
                    with tempfile.TemporaryDirectory() as tmp:
                        path = Path(tmp)/"rows.jsonl"
                        path.write_text("".join(json.dumps(r)+"\n" for r in rows*18))
                        self.assertRaisesRegex(ValueError,"venue class",compare.summary,path)

    def test_adapters_import_on_their_own(self):
        for module in ("enroute","gitbase","git_http","gitbutler","jj","oak","pijul","sapling"):
            with self.subTest(module=module):
                done = subprocess.run([sys.executable,"-B","-c",f"import adapters.{module}"],
                                      cwd=Path(__file__).parent,capture_output=True,text=True)
                self.assertEqual(done.returncode,0,done.stderr)

    def test_loopback_forge_keeps_a_transport_restriction(self):
        with mock.patch.dict(os.environ,GIT_ALLOW_PROTOCOL="file"), tempfile.TemporaryDirectory() as tmp:
            self.assertFalse(git_http.executable())
            with self.assertRaisesRegex(NotImplementedError,"GIT_ALLOW_PROTOCOL"):
                backend("git-http",Path(tmp),"pooled")

    @unittest.skipUnless(HTTP,"http transport not allowed here")
    def test_loopback_forge_refuses_oversized_requests(self):
        with tempfile.TemporaryDirectory() as tmp, opened("git-http",Path(tmp),"pooled") as v:
            v.init_repo()
            url = urlsplit(v.url)
            self.assertEqual(url.hostname,"127.0.0.1")
            path = url.path+"/git-receive-pack"
            with mock.patch("adapters.git_http.MAX_BODY",8):
                for body in (b"x"*9, iter([b"x"*5,b"x"*5])):  # declared length, then chunked
                    with self.subTest(chunked=not isinstance(body,bytes)):
                        link = http.client.HTTPConnection(url.hostname,url.port,timeout=30)
                        self.addCleanup(link.close)
                        link.request("POST",path,body=body)
                        self.assertEqual(link.getresponse().status,413)
            for headers, body in (({"Content-Length":"-1"}, b""),({"Transfer-Encoding":"chunked"}, b"-1\r\n")):
                with self.subTest(negative=next(iter(headers))):
                    link = http.client.HTTPConnection(url.hostname,url.port,timeout=30)
                    self.addCleanup(link.close)
                    link.putrequest("POST",path)
                    for name,value in headers.items():
                        link.putheader(name,value)
                    link.endheaders(body)
                    self.assertEqual(link.getresponse().status,413)

    def test_git_subprocesses_keep_a_transport_restriction(self):
        code = ("import sys; from adapters import gitbase,gitbutler,jj,sapling\n"
                "for env in (gitbase.ENV,jj.environment(),sapling.environment('x'),gitbutler.environment(sys.argv[1])):\n"
                "    print(env['GIT_ALLOW_PROTOCOL'])\n")
        with tempfile.TemporaryDirectory() as home:  # GitButler writes its settings there
            done = subprocess.run([sys.executable,"-B","-c",code,home],cwd=Path(__file__).parent,
                                  env=dict(os.environ,GIT_ALLOW_PROTOCOL="file"),capture_output=True,text=True)
        self.assertEqual(done.stdout.split(),["file"]*4,done.stderr)

    def test_loopback_forge_publication_retries_only_a_held_lock(self):
        def publish(*advances, main="old"):
            # No server: the replies to each push and ref read are scripted.
            v = object.__new__(git_http.GitHttpBackend)
            v.main, v.url = Path("."), "unused"
            replies = iter([subprocess.CompletedProcess([],code,out,"") for code,out in advances])
            v.remote = lambda cost,*args,**kw: next(replies) if cost=="ref_advance" else None
            v.server_main = lambda: main
            facts = subprocess.CompletedProcess([],0,"old tree","")
            with mock.patch("adapters.git_http.git",return_value=facts):
                return v.publish(None,"new","old","tree")

        self.assertTrue(publish((1,"cannot lock ref"),(0," \trefs")))
        self.assertFalse(publish((0,"=\trefs")))
        self.assertFalse(publish((1,"stale info"),main="other"))
        with self.assertRaises(RuntimeError):
            publish((1,"server exploded"))
        with self.assertRaises(RuntimeError):
            publish(*[(1,"cannot lock ref")]*50)

    @unittest.skipUnless(HTTP,"http transport not allowed here")
    def test_loopback_forge_reports_transport_costs(self):
        costs = replay("pooled",2,1,0,engine="git-http")["transport_s"]
        self.assertEqual(sorted(costs),["push","ref_advance","ref_read"])
        self.assertTrue(all(seconds>0 for seconds in costs.values()))
        with tempfile.TemporaryDirectory() as tmp, opened("git-http",Path(tmp),"pooled") as v:
            v.init_repo()
            stranger = v.url.rsplit("/",2)[0]+"/guess/repo.git"
            self.assertTrue(git(v.main,"ls-remote",stranger,check=False).returncode)

    def test_oak_is_not_ranked_with_the_local_tools(self):
        with self.assertRaisesRegex(ValueError,"different venue classes"):
            one_venue([dict(engine="git"),dict(engine="oak")])

    def test_every_forge_backend_reports_transport_costs(self):
        for engine, cls in BACKENDS.items():
            if cls.venue_class != "local_vcs":
                with self.subTest(engine=engine):
                    self.assertTrue(callable(getattr(cls,"transport_costs",None)))

    def test_every_record_carries_the_backend_limits(self):
        for engine in INSTALLED:
            with self.subTest(engine=engine):
                expected = list(getattr(BACKENDS[engine],"limits",()))
                self.assertEqual(bool(expected),engine in ("gitbutler","oak","pijul"))
                record = replay("pooled",1,1,0,engine=engine)
                self.assertEqual(record["limits"],expected)
                self.assertEqual(record["venue_class"],BACKENDS[engine].venue_class)
                self.assertEqual(bench.run("worktree","independent",1,engine=engine)["limits"],expected)
                self.assertEqual(setup_probe.probe(1,True,0,engine=engine)["limits"],expected)
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    goodput.main(["bench","--engine",engine,"--agents","1","--rounds","1","--delay","0"])
                self.assertEqual(out.getvalue().count("WARNING"),len(expected))

    def test_failed_and_unsupported_records_carry_the_limits_too(self):
        for engine in INSTALLED:
            expected = list(getattr(BACKENDS[engine],"limits",()))
            for script, args in (("queue_run.py",("--modes","clone","--workers","1","--rounds","1")),
                                 ("bench.py",("--workers","101","--workloads","independent"))):
                with self.subTest(engine=engine, script=script):
                    done = subprocess.run([sys.executable,"-B",script,"--engine",engine,*args],
                                          cwd=Path(__file__).parent,capture_output=True,text=True)
                    rows = [json.loads(line) for line in done.stdout.splitlines()]
                    for row in rows:
                        if not row["valid"]:
                            self.assertEqual(row["limits"],expected)
                    if script=="bench.py" or engine=="pijul":
                        self.assertFalse(all(row["valid"] for row in rows))
            with self.subTest(engine=engine, script="matched.py"):
                row = matched.trial(dict(next(matched.cells()),engine=engine,mode="nonsense"))
                self.assertEqual((row["valid"],row["limits"]),(False,expected))

    def test_shared_oracle(self):
        for engine in INSTALLED:
            for policy in POLICIES:
                # A backend limited to one change per publication has no batched queue.
                if policy=="batched_queue" and getattr(BACKENDS[engine],"max_group",None)==1:
                    continue
                for mode, expected in (("semantic",7),("textual",10)):
                    with self.subTest(engine=engine,policy=policy,mode=mode):
                        r = replay("pooled",2,5,0,engine=engine,policy=policy,
                                   conflict_mode=mode,conflict_rate=.3,retries=20,backoff_ms=1)
                        self.assertEqual(r["verified"],expected)
                        self.assertEqual(sum(e["status"]=="semantic" for e in r["events"]),10-expected)
                        if mode=="semantic":
                            self.assertEqual(r["text_rejects"],0)
                        if policy!="optimistic_rebase":
                            self.assertEqual(len(r["checks"]),sum(a["clean"] for a in r["assemblies"]))
