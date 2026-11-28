from datetime import date

def run(args, ctx):
    d = date.today()
    return f"Today is {d.isoformat()} ({d.strftime('%A')})."