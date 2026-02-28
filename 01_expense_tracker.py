# ============================================================
# PROJECT 1: Personal Expense Tracker
# ============================================================

import json
import os
from datetime import datetime, date
from collections import defaultdict

DATA_FILE = "expenses.json"

CATEGORIES = [
    "Food & Dining", "Transport", "Shopping", "Entertainment",
    "Bills & Utilities", "Health", "Travel", "Education",
    "Groceries", "Rent", "Salary", "Freelance", "Other"
]

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE) as f:
            return json.load(f)
    return {"expenses": [], "budget": {}}

def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)

def add_expense(data):
    print("\n--- ADD EXPENSE ---")
    try:
        amount = float(input("Amount (₹/$): ").strip())
    except ValueError:
        print("Invalid amount!"); return

    print("Categories:")
    for i, c in enumerate(CATEGORIES, 1):
        print(f"  {i:2}. {c}")
    try:
        cat_idx = int(input("Category #: ")) - 1
        category = CATEGORIES[cat_idx] if 0 <= cat_idx < len(CATEGORIES) else "Other"
    except (ValueError, IndexError):
        category = "Other"

    description = input("Description: ").strip() or "—"
    date_str = input(f"Date (YYYY-MM-DD, Enter=today): ").strip()
    if not date_str:
        date_str = date.today().isoformat()
    else:
        try:
            datetime.strptime(date_str, "%Y-%m-%d")
        except ValueError:
            print("Invalid date, using today.")
            date_str = date.today().isoformat()

    expense = {
        "id": max([e["id"] for e in data["expenses"]], default=0) + 1,
        "amount": amount,
        "category": category,
        "description": description,
        "date": date_str,
        "type": "expense"
    }
    data["expenses"].append(expense)
    save_data(data)
    print(f"✅ Added: {category} — {amount:.2f} on {date_str}")

def add_income(data):
    print("\n--- ADD INCOME ---")
    try:
        amount = float(input("Amount (₹/$): ").strip())
    except ValueError:
        print("Invalid amount!"); return
    source = input("Source (Salary/Freelance/Other): ").strip() or "Other"
    description = input("Description: ").strip() or "—"
    date_str = date.today().isoformat()
    data["expenses"].append({
        "id": max([e["id"] for e in data["expenses"]], default=0) + 1,
        "amount": amount,
        "category": source,
        "description": description,
        "date": date_str,
        "type": "income"
    })
    save_data(data)
    print(f"✅ Income added: {amount:.2f}")

def view_summary(data):
    if not data["expenses"]:
        print("No transactions yet."); return
    now = datetime.now()
    month_expenses = [e for e in data["expenses"]
                       if e["date"].startswith(f"{now.year}-{now.month:02d}")
                       and e["type"] == "expense"]
    month_income = [e for e in data["expenses"]
                     if e["date"].startswith(f"{now.year}-{now.month:02d}")
                     and e["type"] == "income"]

    total_exp = sum(e["amount"] for e in month_expenses)
    total_inc = sum(e["amount"] for e in month_income)
    balance = total_inc - total_exp

    print(f"\n{'='*55}")
    print(f"  📊 SUMMARY — {now.strftime('%B %Y')}")
    print(f"{'='*55}")
    print(f"  💰 Income:   {total_inc:>10,.2f}")
    print(f"  💸 Expenses: {total_exp:>10,.2f}")
    b_icon = "✅" if balance >= 0 else "❌"
    print(f"  {b_icon} Balance:  {balance:>10,.2f}")

    # Category breakdown
    by_cat = defaultdict(float)
    for e in month_expenses:
        by_cat[e["category"]] += e["amount"]
    if by_cat:
        print(f"\n  📂 Expenses by Category:")
        print(f"  {'─'*45}")
        for cat, amt in sorted(by_cat.items(), key=lambda x: -x[1]):
            pct = amt / total_exp * 100 if total_exp > 0 else 0
            bar = "█" * int(pct / 5)
            print(f"  {cat:22s} {amt:>8,.2f}  {bar} {pct:.1f}%")

    # Budget check
    if data["budget"]:
        print(f"\n  🎯 Budget Status:")
        for cat, budget in data["budget"].items():
            spent = by_cat.get(cat, 0)
            pct = spent / budget * 100 if budget > 0 else 0
            status = "✅" if pct <= 80 else ("⚠️" if pct <= 100 else "❌ OVER!")
            print(f"  {cat:22s} {spent:>8,.2f}/{budget:,.2f}  {status} ({pct:.0f}%)")

def view_transactions(data, n=20):
    expenses = sorted(data["expenses"], key=lambda x: x["date"], reverse=True)[:n]
    if not expenses:
        print("No transactions."); return
    print(f"\n  {'#':>4}  {'Date':12} {'Type':8} {'Category':20} {'Amount':>10}  {'Description'}")
    print(f"  {'─'*75}")
    for e in expenses:
        icon = "💸" if e["type"] == "expense" else "💰"
        print(f"  {e['id']:>4}  {e['date']:12} {icon:8} {e['category']:20} {e['amount']:>10,.2f}  {e['description']}")

def set_budget(data):
    print("\n--- SET MONTHLY BUDGET ---")
    print("Categories:")
    for i, c in enumerate(CATEGORIES[:10], 1):
        print(f"  {i:2}. {c}")
    try:
        idx = int(input("Category #: ")) - 1
        cat = CATEGORIES[idx]
        amount = float(input(f"Monthly budget for '{cat}': "))
        data["budget"][cat] = amount
        save_data(data)
        print(f"✅ Budget set: {cat} = {amount:.2f}/month")
    except (ValueError, IndexError):
        print("Invalid input!")

def delete_transaction(data):
    view_transactions(data)
    try:
        tid = int(input("\nEnter transaction ID to delete: "))
        t = next((e for e in data["expenses"] if e["id"] == tid), None)
        if t:
            data["expenses"].remove(t)
            save_data(data)
            print(f"✅ Deleted: {t['description']} ({t['amount']:.2f})")
        else:
            print("Not found!")
    except ValueError:
        print("Invalid ID!")

def export_csv(data):
    import csv
    filename = f"expenses_{date.today().isoformat()}.csv"
    with open(filename, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["id","date","type","category","amount","description"])
        writer.writeheader()
        writer.writerows(data["expenses"])
    print(f"✅ Exported to {filename}")

def main():
    data = load_data()
    print("=" * 50)
    print("      💰 PERSONAL EXPENSE TRACKER")
    print("=" * 50)
    while True:
        print("\n  1. ➕ Add expense")
        print("  2. 💰 Add income")
        print("  3. 📊 Monthly summary")
        print("  4. 📋 View recent transactions")
        print("  5. 🎯 Set monthly budget")
        print("  6. 🗑️  Delete transaction")
        print("  7. 📤 Export to CSV")
        print("  8. 🚪 Quit")
        choice = input("\nChoose: ").strip()
        if choice == "1": add_expense(data)
        elif choice == "2": add_income(data)
        elif choice == "3": view_summary(data)
        elif choice == "4": view_transactions(data)
        elif choice == "5": set_budget(data)
        elif choice == "6": delete_transaction(data)
        elif choice == "7": export_csv(data)
        elif choice == "8": print("\nBye! 💸"); break
        else: print("Invalid choice!")

if __name__ == "__main__":
    main()
