from flask import Flask, render_template, request, redirect
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from sqlalchemy.sql import func

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///expenses.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

# 新版
CATEGORIES = [
    "食物", "交通", "娛樂", "日用品", "飲料", "服飾", 
    "醫療", "教育", "旅遊", "保險", "水電瓦斯", 
    "通訊", "網路", "禮金", "投資", "其他"
]

class Expense(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    amount = db.Column(db.Float, nullable=False)
    category = db.Column(db.String(50), nullable=False)
    note = db.Column(db.String(200))
    date = db.Column(db.Date, default=datetime.utcnow)

with app.app_context():
    db.create_all()

# ===== 首頁 =====
@app.route("/")
def index():
    expenses = Expense.query.order_by(Expense.date.desc()).all()
    total = db.session.query(func.sum(Expense.amount)).scalar() or 0
    days = db.session.query(func.count(func.distinct(Expense.date))).scalar() or 1
    avg = total / days
    return render_template("index.html", expenses=expenses, avg=avg)

# ===== 新增紀錄 =====
@app.route("/add", methods=["GET", "POST"])
def add():
    if request.method == "POST":
        amount = float(request.form["amount"])
        category = request.form["category"]
        if category == "其他":
            category = request.form.get("otherCategory", "其他").strip() or "其他"
        note = request.form["note"]
        date = datetime.strptime(request.form["date"], "%Y-%m-%d")
        new_expense = Expense(amount=amount, category=category, note=note, date=date)
        db.session.add(new_expense)
        db.session.commit()
        return redirect("/")
    return render_template("add.html", categories=CATEGORIES)

# ===== 編輯紀錄 =====
@app.route("/edit/<int:id>", methods=["GET", "POST"])
def edit(id):
    expense = Expense.query.get_or_404(id)
    if request.method == "POST":
        expense.amount = float(request.form["amount"])
        category = request.form["category"]
        if category == "其他":
            category = request.form.get("otherCategory", "其他").strip() or "其他"
        expense.category = category
        expense.note = request.form["note"]
        expense.date = datetime.strptime(request.form["date"], "%Y-%m-%d")
        db.session.commit()
        return redirect("/")
    return render_template("edit.html", expense=expense, categories=CATEGORIES)

# ===== 刪除紀錄 =====
@app.route("/delete/<int:id>")
def delete(id):
    expense = Expense.query.get_or_404(id)
    db.session.delete(expense)
    db.session.commit()
    return redirect("/")

# ===== 圓餅圖 =====
@app.route("/chart")
def chart():
    from sqlalchemy import extract
    today = datetime.today()
    year, month = today.year, today.month

    # 分類統計（本月）
    results = (
        db.session.query(Expense.category, func.sum(Expense.amount))
        .filter(extract('year', Expense.date) == year)
        .filter(extract('month', Expense.date) == month)
        .group_by(Expense.category)
        .all()
    )
    labels = [r[0] for r in results]
    values = [r[1] for r in results]

    # 顏色自動分配
    colors = ["#FF6384","#36A2EB","#FFCE56","#4BC0C0","#9966FF","#FF9F40","#8B0000","#008000","#00008B","#FF69B4","#00CED1","#FFA500"]
    chart_colors = colors[:len(labels)]

    # 本月最大消費
    max_expense = db.session.query(func.max(Expense.amount)).filter(
        extract('year', Expense.date) == year,
        extract('month', Expense.date) == month
    ).scalar() or 0

    return render_template("chart.html", labels=labels, values=values, colors=chart_colors, max_expense=max_expense, year=year, month=month)

if __name__ == "__main__":
    app.run(debug=True)
