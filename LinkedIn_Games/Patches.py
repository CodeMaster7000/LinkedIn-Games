      g.reset()
      self.assertFalse(g.complete)
  def test_repeatable(self):
   for level in range(3):
    for mode in(2,):
     key=BoardID(mode,level,165)
     a,b=(make(key),make(BoardID.parse(key.code())))
     self.assertEqual(a.puzzle,b.puzzle)
 suite=unittest.defaultTestLoader.loadTestsFromTestCase(EngineTests)
 return unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful()
def main():
 ap=argparse.ArgumentParser(description='Gridroom | Patchwork')
 ap.add_argument('--difficulty',choices=('easy','medium','hard'),default='medium')
 ap.add_argument('--size',type=int,choices=(6,7,8),default=0,help='Optional fixed Patchwork size. Defaults to 6, 7 or 8 by level.')
 ap.add_argument('--seed',type=int,help='A non-negative integer below 2**48.')
 ap.add_argument('--code',help='Replay a complete board code. Overrides the other settings.')
 ap.add_argument('--self-test',action='store_true',help='Run engine tests without a display.')
 args=ap.parse_args()
 if args.self_test:
  return 0 if self_test()else 1
 try:
  if args.code:
   spec=BoardID.parse(args.code)
  else:
   spec=BoardID(2,LEVELS.index(args.difficulty.title()),args.seed if args.seed is not None else secrets.randbits(48),args.size)
 except ValueError as exc:
  ap.error(str(exc))
 try:
  import tkinter as tk
 except ImportError:
  ap.exit(1,'Gridroom requires Python with Tkinter. On Debian or Ubuntu install python3-tk.\n')
 try:
  root=tk.Tk()
 except tk.TclError as exc:
  ap.exit(1,f'Gridroom needs a graphical desktop and Tk. {exc}\n')
 Gridroom(root,spec)
 root.mainloop()
 return 0
if __name__=='__main__':
 raise SystemExit(main())
