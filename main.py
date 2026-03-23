import asyncio
import argparse
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

def run_phase1():
    print("\n Running Phase 1: AI Area Analysis...")
    os.system("python3 agents/agent.py")

def run_phase2():
    print("\n Running Phase 2: Live Scraping + Analysis...")
    os.system("python3 analysis/phase2.py")

def run_all():
    run_phase1()
    run_phase2()

def show_report():
    report = "outputs/final_shortlist.md"
    if os.path.exists(report):
        os.system(f"less {report}")
    else:
        print("No report found. Run: python3 main.py --run all")

def copy_to_desktop():
    import glob
    win_users = glob.glob("/mnt/c/Users/*/Desktop")
    if win_users:
        desktop = win_users[0]
        os.system(f"cp outputs/*.md '{desktop}/'")
        os.system(f"cp outputs/*.json '{desktop}/'")
        print(f"Files copied to: {desktop}")
    else:
        print("Windows Desktop not found. Files are in: outputs/")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Mumbai Rental Finder - Personalised for Prabhadevi Office"
    )
    parser.add_argument("--run", 
        choices=["phase1", "phase2", "all", "report", "desktop"],
        default="all",
        help="""
        phase1  = AI area analysis only (no scraping)
        phase2  = Live scrape NoBroker + Housing.com
        all     = Run everything end to end
        report  = View saved report
        desktop = Copy reports to Windows Desktop
        """
    )
    args = parser.parse_args()

    print("="*60)
    print("  MUMBAI RENTAL FINDER")
    print("  Office: One International Center, Prabhadevi")
    print("  Budget: Rs 35,000 - Rs 55,000/month")
    print("="*60)

    if args.run == "phase1":
        run_phase1()
    elif args.run == "phase2":
        run_phase2()
    elif args.run == "all":
        run_all()
    elif args.run == "report":
        show_report()
    elif args.run == "desktop":
        copy_to_desktop()
