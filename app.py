from flask import Flask, render_template, request, redirect, session, send_file
from flask_sqlalchemy import SQLAlchemy
from openpyxl import Workbook
import os


app = Flask(__name__)
app.secret_key = "super_secret_key"


# -------- Database Setup --------
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///inventory.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# -------- Model (Table) --------
class Item(db.Model):
    id    = db.Column(db.Integer, primary_key=True)
    name  = db.Column(db.String(100), nullable=False)
    qty   = db.Column(db.Integer, nullable=False)
    price = db.Column(db.Float, nullable=False)

with app.app_context():
    db.create_all()


# -------- Routes --------

# HOME PAGE – USES home.html
@app.route('/')
def home():
    total_items = Item.query.count()

    total_qty = db.session.query(db.func.sum(Item.qty)).scalar() or 0

    total_value = db.session.query(
        db.func.sum(Item.qty * Item.price)
    ).scalar() or 0

    return render_template(
        'home.html',
        total_items=total_items,
        total_qty=total_qty,
        total_value=total_value
    )



# ADD ITEM – USES add.html
@app.route('/add', methods=['GET', 'POST'])
def add_item():
    if request.method == 'POST':
        name  = request.form['name']
        qty   = int(request.form['qty'])
        price = float(request.form['price'])

        new_item = Item(name=name, qty=qty, price=price)
        db.session.add(new_item)
        db.session.commit()
        return redirect('/list')

    return render_template('add.html')


# LIST ITEMS – USES list.html
@app.route('/list')
def list_items():
    if 'admin' not in session:
        return redirect('/login')

    # Get page number from URL
    page = request.args.get('page', 1, type=int)

    # Search logic
    search = request.args.get("search", "")

    if search:
        query = Item.query.filter(Item.name.ilike(f"%{search}%"))
    else:
        query = Item.query

    # Pagination (10 per page)
    items = query.paginate(page=page, per_page=10)

    return render_template(
        'list.html',
        items=items,
        search=search
    )



# EDIT ITEM – ALSO USES add.html (edit mode)
@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        user = request.form['username']
        pwd  = request.form['password']

        if user == "admin" and pwd == "1234":
            session['admin'] = True
            return redirect('/')
        else:
            return render_template('login.html', error="Invalid Credentials!")

    return render_template('login.html')

#logout

@app.route('/logout')
def logout():
    session.pop('admin', None)
    return redirect('/login')

# Export

@app.route('/export')
def export_excel():
    if 'admin' not in session:
        return redirect('/login')

    items = Item.query.all()

    wb = Workbook()
    ws = wb.active
    ws.title = "Inventory Report"

    # Header
    ws.append(["ID", "Name", "Qty", "Price", "Value"])

    total_value = 0

    for item in items:
        row_value = item.qty * item.price
        total_value += row_value

        ws.append([
            item.id,
            item.name,
            item.qty,
            item.price,
            row_value
        ])

    ws.append([])
    ws.append(["", "", "", "Total Value", total_value])

    filepath = "inventory_report.xlsx"
    wb.save(filepath)

    return send_file(filepath, as_attachment=True)


# DELETE ITEM
@app.route('/delete/<int:id>')
def delete_item(id):
    item = Item.query.get_or_404(id)
    db.session.delete(item)
    db.session.commit()
    return redirect('/list')


# -------- Run Server --------
if __name__ == '__main__':
    app.run(debug=True)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)




