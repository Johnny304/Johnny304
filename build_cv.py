#!/usr/bin/env python3
"""Generate a professionally rewritten production-planning CV."""

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.lib.colors import Color, HexColor

OUT = "/workspace/CV-Phung_Ngoc_Duy-Production_Planning.pdf"

PAGE_W, PAGE_H = A4
LEFT = 16 * mm
RIGHT = PAGE_W - 16 * mm
WIDTH = RIGHT - LEFT

RED = HexColor("#B71C1C")
DARK = HexColor("#1A1A1A")
BODY = HexColor("#2C2C2C")
MUTED = HexColor("#5A5A5A")
LINE = HexColor("#222222")
RULE = HexColor("#C9C9C9")


def wrap(c, text, font, size, max_width):
    words = text.split()
    lines, current = [], ""
    for word in words:
        trial = word if not current else f"{current} {word}"
        if c.stringWidth(trial, font, size) <= max_width:
            current = trial
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


class CV:
    def __init__(self, path):
        self.c = canvas.Canvas(path, pagesize=A4)
        self.c.setTitle("CV - Phung Ngoc Duy - Production Planning")
        self.c.setAuthor("Phung Ngoc Duy")
        self.y = PAGE_H - 14 * mm
        self.page = 1

    def footer(self):
        self.c.setFillColor(MUTED)
        self.c.setFont("Times-Italic", 8)
        self.c.drawString(LEFT, 9 * mm, "Phung Ngoc Duy  |  Production Planning CV")
        self.c.drawRightString(RIGHT, 9 * mm, f"Page {self.page}")

    def new_page(self):
        self.footer()
        self.c.showPage()
        self.page += 1
        self.y = PAGE_H - 14 * mm

    def ensure(self, need):
        if self.y - need < 14 * mm:
            self.new_page()

    def section(self, title):
        self.ensure(12 * mm)
        self.y -= 5.2 * mm
        self.c.setFillColor(RED)
        self.c.setFont("Times-Bold", 12)
        self.c.drawString(LEFT, self.y, title)
        self.y -= 2.2 * mm
        self.c.setStrokeColor(LINE)
        self.c.setLineWidth(1.15)
        self.c.line(LEFT, self.y, RIGHT, self.y)
        self.y -= 4.6 * mm

    def paragraph(self, text, size=9.4, leading=12.1, font="Times-Roman", color=BODY):
        lines = wrap(self.c, text, font, size, WIDTH)
        self.ensure(len(lines) * leading + 2)
        self.c.setFillColor(color)
        self.c.setFont(font, size)
        for line in lines:
            self.c.drawString(LEFT, self.y, line)
            self.y -= leading
        self.y -= 1.2 * mm

    def heading_row(self, left, right, left_size=10.5, italic_right=True):
        self.ensure(8 * mm)
        self.c.setFillColor(DARK)
        self.c.setFont("Times-Bold", left_size)
        self.c.drawString(LEFT, self.y, left)
        self.c.setFillColor(RED)
        self.c.setFont("Times-Italic" if italic_right else "Times-Bold", 9.2)
        self.c.drawRightString(RIGHT, self.y, right)
        self.y -= 4.0 * mm

    def subhead(self, text):
        self.ensure(6 * mm)
        self.c.setFillColor(DARK)
        self.c.setFont("Times-BoldItalic", 9.4)
        self.c.drawString(LEFT, self.y, text)
        self.y -= 3.8 * mm

    def bullets(self, items, size=9.2, leading=11.8):
        bullet_x = LEFT + 2.2 * mm
        text_x = LEFT + 6.4 * mm
        text_w = RIGHT - text_x
        for item in items:
            lines = wrap(self.c, item, "Times-Roman", size, text_w)
            need = len(lines) * leading + 1.1 * mm
            self.ensure(need)
            self.c.setFillColor(DARK)
            self.c.setFont("Times-Bold", size)
            self.c.drawString(bullet_x, self.y, "•")
            self.c.setFillColor(BODY)
            self.c.setFont("Times-Roman", size)
            for i, line in enumerate(lines):
                self.c.drawString(text_x, self.y, line)
                self.y -= leading
            self.y -= 0.7 * mm
        self.y -= 0.8 * mm

    def header(self):
        self.c.setFillColor(RED)
        self.c.setFont("Times-Bold", 22)
        self.c.drawCentredString(PAGE_W / 2, self.y, "PHUNG NGOC DUY")
        self.y -= 5.2 * mm
        self.c.setFillColor(MUTED)
        self.c.setFont("Times-Italic", 9.4)
        self.c.drawCentredString(
            PAGE_W / 2,
            self.y,
            "Production Planning  |  Inventory Optimization  |  Warehouse & Transportation",
        )
        self.y -= 4.4 * mm
        self.c.setFillColor(BODY)
        self.c.setFont("Times-Roman", 8.7)
        self.c.drawCentredString(
            PAGE_W / 2,
            self.y,
            "Ho Chi Minh City, Vietnam  |  duy.phung403@gmail.com  |  (+84) 89 813 0045  |  linkedin.com/in/phungngocduy",
        )
        self.y -= 2.6 * mm
        self.c.setStrokeColor(LINE)
        self.c.setLineWidth(0.8)
        self.c.line(LEFT, self.y, RIGHT, self.y)
        self.y -= 1.5 * mm

    def build(self):
        self.header()

        self.section("PROFILE")
        self.paragraph(
            "Results-oriented production planning and supply chain professional with over four years of experience "
            "in production planning, inventory optimization, warehouse operations, and transportation management. "
            "Skilled in aligning production capacity with demand, developing replenishment models, balancing inventory "
            "across warehouse networks, and using Python and performance dashboards to automate planning workflows. "
            "Proven ability to improve on-time production, increase fulfillment rates, reduce transportation costs, "
            "and deliver measurable operational improvements. Seeking a production planning or supply chain management "
            "role focused on operational excellence and continuous improvement."
        )

        self.section("WORK EXPERIENCE")
        self.heading_row("ASHLEY FURNITURE", "")
        self.heading_row("Global Supply Planning", "October 2025 – Present", left_size=10.2)
        self.subhead("Supply Planning & Inventory Optimization")
        self.bullets(
            [
                "Managed end-to-end supply planning for in-house manufacturing in Vietnam, covering approximately 300 SKUs across casegoods and bedding and aligning production capacity with global demand.",
                "Coordinated with factory teams to mitigate material, demand, manpower, and production risks, improving on-time production from 85% to 95%.",
                "Designed a bonded-warehouse replenishment model that improved inventory flow and container utilization, increasing demand fulfillment from 70% to 85%.",
                "Optimized inventory allocation across six US warehouses and one bonded warehouse in Vietnam using shippable inventory and safety-stock levels.",
                "Conducted material and cost analysis using MOQ and replacement-part warranty constraints to support procurement decisions while maintaining service-level targets.",
            ]
        )
        self.subhead("Continuous Improvement & Automation")
        self.bullets(
            [
                "Developed a Python-based replenishment model to standardize planning logic, improve data accuracy, and accelerate decision-making.",
                "Built Power BI and HTML dashboards with SQL and Python to visualize OTIF, supplier performance, demand fulfillment, and demand fluctuation, improving performance transparency and data accuracy.",
                "Built an end-to-end automation tool for system data input and data extraction, reducing manual planning workload by approximately 80%.",
            ]
        )

        self.heading_row("SHOPEE", "")
        self.heading_row("Inventory Distribution Planner", "July 2024 – September 2025", left_size=10.2)
        self.subhead("Inventory Planning")
        self.bullets(
            [
                "Analyzed inventory, regional demand, and warehouse capacity using sales ratios, safety stock, and days on hand to identify imbalances and stock-out risks.",
                "Executed stock-balancing actions across the warehouse network, increasing local fulfillment to 90% and reducing logistics costs for more than 10 Outright shops (Unilever, Huggy, Bobby) and over 7,000 SKUs.",
                "Coordinated with Supply Planning to align fulfillment strategy with inbound plans, demand forecasts, and stock targets.",
                "Developed a Python replenishment model to reduce planning errors and improve planning efficiency.",
            ]
        )
        self.subhead("Warehouse and Transportation Management")
        self.bullets(
            [
                "Managed the monthly transportation budget and built cost dashboards across business lines to improve KPI monitoring and cost transparency.",
                "Reduced Cost per Transfer Item (CPTI) by 20% by maintaining truck utilization above 90% and implementing alternative transport modes with 3PL partners.",
                "Built automated warehouse dashboards to monitor putaway progress and live-stock availability, especially during campaign periods.",
                "Adjusted transportation plans during capacity or workforce constraints to prevent warehouse bottlenecks and improve service reliability.",
            ]
        )

        self.heading_row("DB SCHENKER", "")
        self.heading_row("Distribution Coordinator", "November 2023 – June 2024", left_size=10.2)
        self.bullets(
            [
                "Oversaw land distribution of approximately 10 trucks and 150 CBM per day for FMCG, chemical, and electronics accounts, ensuring lead-time compliance and service quality.",
                "Optimized delivery routes and selected regional 3PL partners to reduce transportation cost and improve delivery time.",
                "Planned transport modes and trucking schedules for distribution and reverse logistics, achieving a 98% delivery KPI.",
                "Developed account-level cost reports to improve revenue, profit, and P&L transparency.",
            ]
        )

        self.ensure(52 * mm)
        if self.y > PAGE_H - 30 * mm:
            self.heading_row("DB SCHENKER", "")
        self.heading_row("Customs Operations Officer", "July 2022 – October 2023", left_size=10.2)
        self.bullets(
            [
                "Managed inbound shipments end-to-end, including CDS declarations, customs clearance, and trucking operations.",
                "Maintained SKU-level tariff and HS-code master data and processed customs declarations in the VNACCS system under various Incoterms.",
                "Collaborated with shipping lines, subcontractors, and the Customs General Department to streamline clearance procedures.",
                "Coordinated with the HSSE team to complete TAPA FSR Level C certification requirements for South Land Hub.",
            ]
        )

        self.section("ACADEMIC BACKGROUND")
        self.heading_row("TON DUC THANG UNIVERSITY, HO CHI MINH CITY", "August 2018 – August 2022")
        self.c.setFillColor(DARK)
        self.c.setFont("Times-BoldItalic", 9.4)
        self.c.drawString(LEFT, self.y, "Bachelor of International Business")
        self.y -= 3.8 * mm
        self.bullets(
            [
                "GPA: 7.3/10",
                "Relevant coursework: Global Supply Chain Management, International Strategies, Financial Management, International Payments",
            ]
        )

        self.heading_row(
            "VIETNAM LOGISTICS AND AVIATION SCHOOL (VILAS)",
            "September 2019 – April 2021",
        )
        self.c.setFillColor(DARK)
        self.c.setFont("Times-BoldItalic", 9.4)
        self.c.drawString(LEFT, self.y, "FIATA Diploma in Freight Forwarding")
        self.y -= 3.8 * mm
        self.bullets(
            [
                "GPA: 7.98/10",
                "Relevant training: Freight Logistics Operations, Sea Transport, Air Transport, and Multimodal Transport Management",
                "Projects: Apparel export from Vietnam to Los Angeles; oversized and overweight cargo handling; mango export to the US market",
            ]
        )

        self.section("SKILLS")
        self.bullets(
            [
                "Core skills: Production planning, inventory optimization, warehouse operations, transportation management, vendor and 3PL coordination",
                "Soft skills: Detail-oriented, English communication, teamwork, problem solving",
                "Technical skills: Microsoft Office, Power BI, SQL, Python, HTML dashboards, data analytics, KPI dashboards, process automation",
            ]
        )

        self.section("CERTIFICATIONS")
        self.paragraph(
            "FIATA Diploma in Freight Forwarding  |  Microsoft Office Specialist  |  Preliminary English Test (B1, 160/170)",
            size=9.4,
            leading=12,
        )

        self.footer()
        self.c.save()


if __name__ == "__main__":
    CV(OUT).build()
    print(OUT)
