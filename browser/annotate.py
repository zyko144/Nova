"""42: annotate a capture (pen, arrow, rectangle, blur, text) before saving."""
import math
from PySide6.QtCore import Qt,QPoint,QPointF,QRect,QRectF
from PySide6.QtGui import QPainter,QPen,QColor,QPixmap,QFont,QPolygonF,QImage
from PySide6.QtWidgets import QDialog,QVBoxLayout,QHBoxLayout,QPushButton,QLabel,QWidget,QInputDialog,QButtonGroup,QScrollArea

TOOLS=[('pen','Crayon'),('arrow','Flèche'),('rect','Cadre'),('blur','Flou'),('text','Texte')]
COLORS=['#ff4d6d','#ffd166','#06d6a0','#4cc9f0','#b388ff','#ffffff']


class Canvas(QWidget):
    def __init__(self,pixmap):
        super().__init__();self.base=pixmap;self.image=pixmap.copy();self.history=[];self.tool='pen';self.color=QColor(COLORS[0])
        self.start=None;self.current=None;self.points=[];self.setFixedSize(pixmap.size()/pixmap.devicePixelRatio());self.setCursor(Qt.CursorShape.CrossCursor)
    def scale(self):return self.image.devicePixelRatio()
    def mousePressEvent(self,event):
        p=event.position().toPoint()
        if self.tool=='text':
            text,ok=QInputDialog.getText(self,'Texte','Texte à ajouter :')
            if ok and text.strip():self.commit(lambda painter:self.draw_text(painter,p,text.strip()))
            return
        self.start=p;self.current=p;self.points=[p]
    def mouseMoveEvent(self,event):
        if self.start is None:return
        self.current=event.position().toPoint();self.points.append(self.current);self.update()
    def mouseReleaseEvent(self,event):
        if self.start is None:return
        start,end,points=self.start,event.position().toPoint(),list(self.points);self.start=None
        if self.tool=='blur':self.blur(QRect(start,end).normalized())
        else:self.commit(lambda painter:self.draw_shape(painter,start,end,points))
    def pen(self):return QPen(self.color,4,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap,Qt.PenJoinStyle.RoundJoin)
    def draw_shape(self,painter,start,end,points):
        painter.setPen(self.pen());painter.setBrush(Qt.BrushStyle.NoBrush)
        if self.tool=='pen' and len(points)>1:
            for a,b in zip(points,points[1:]):painter.drawLine(a,b)
        elif self.tool=='rect':painter.drawRoundedRect(QRect(start,end).normalized(),6,6)
        elif self.tool=='arrow':
            painter.drawLine(start,end);angle=math.atan2(end.y()-start.y(),end.x()-start.x())
            head=QPolygonF([QPointF(end),QPointF(end.x()-16*math.cos(angle-.45),end.y()-16*math.sin(angle-.45)),QPointF(end.x()-16*math.cos(angle+.45),end.y()-16*math.sin(angle+.45))])
            painter.setBrush(self.color);painter.drawPolygon(head)
    def draw_text(self,painter,point,text):
        font=QFont('Segoe UI');font.setPixelSize(22);font.setWeight(QFont.Weight.DemiBold);painter.setFont(font)
        painter.setPen(QColor(0,0,0,160));painter.drawText(point+QPoint(1,1),text);painter.setPen(self.color);painter.drawText(point,text)
    def commit(self,draw):
        self.history.append(self.image.copy());painter=QPainter(self.image);painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.scale(self.scale(),self.scale());draw(painter);painter.end();self.update()
    def blur(self,rect):
        if rect.width()<4 or rect.height()<4:return
        s=self.scale();area=QRect(int(rect.x()*s),int(rect.y()*s),int(rect.width()*s),int(rect.height()*s))
        self.history.append(self.image.copy())
        piece=self.image.copy(area).toImage();small=piece.scaled(max(1,piece.width()//14),max(1,piece.height()//14),Qt.AspectRatioMode.IgnoreAspectRatio,Qt.TransformationMode.SmoothTransformation)
        blurred=small.scaled(piece.size(),Qt.AspectRatioMode.IgnoreAspectRatio,Qt.TransformationMode.FastTransformation)
        painter=QPainter(self.image);painter.drawImage(area,blurred);painter.end();self.update()
    def undo(self):
        if self.history:self.image=self.history.pop();self.update()
    def paintEvent(self,event):
        painter=QPainter(self);painter.setRenderHint(QPainter.RenderHint.Antialiasing);painter.drawPixmap(0,0,self.image)
        if self.start is not None and self.tool!='text':
            if self.tool=='blur':painter.setPen(QPen(QColor('#ffffff'),1,Qt.PenStyle.DashLine));painter.drawRect(QRect(self.start,self.current).normalized())
            else:self.draw_shape(painter,self.start,self.current,self.points)


class AnnotateDialog(QDialog):
    def __init__(self,parent,pixmap):
        super().__init__(parent);self.setWindowTitle('Annoter la capture');self.result_pixmap=None
        from ui import styled
        self.setStyleSheet(styled('QDialog{background:#100c19}QPushButton{background:#22192f;color:#ece4f8;border:1px solid #3d2c57;border-radius:9px;padding:7px 12px;font-size:13px}QPushButton:checked{background:#3a2160;border-color:#9b6cf0}QPushButton#primary{background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #7c3dff,stop:1 #a15cff);border:0;color:white;font-weight:600}QScrollArea{border:0;background:#08060e}',parent))
        root=QVBoxLayout(self);bar=QHBoxLayout();self.canvas=Canvas(pixmap);group=QButtonGroup(self)
        for key,label in TOOLS:
            button=QPushButton(label);button.setCheckable(True);button.setChecked(key=='pen');group.addButton(button)
            button.clicked.connect(lambda checked=False,k=key:setattr(self.canvas,'tool',k));bar.addWidget(button)
        bar.addSpacing(12)
        for color in COLORS:
            swatch=QPushButton();swatch.setFixedSize(26,26);swatch.setProperty('nova_fixed_colors',True);swatch.setStyleSheet(f'background:{color};border-radius:13px;border:2px solid #3a2a52')
            swatch.clicked.connect(lambda checked=False,c=color:setattr(self.canvas,'color',QColor(c)));bar.addWidget(swatch)
        bar.addStretch();undo=QPushButton('Annuler le dernier');undo.clicked.connect(self.canvas.undo);bar.addWidget(undo)
        save=QPushButton('Enregistrer');save.setObjectName('primary');save.clicked.connect(self.finish);bar.addWidget(save)
        root.addLayout(bar);scroll=QScrollArea();scroll.setWidget(self.canvas);scroll.setAlignment(Qt.AlignmentFlag.AlignCenter);root.addWidget(scroll,1)
        screen=parent.screen().availableGeometry() if parent else QRect(0,0,1400,900)
        self.resize(min(screen.width()-80,self.canvas.width()+60),min(screen.height()-80,self.canvas.height()+110))
    def finish(self):
        self.result_pixmap=self.canvas.image;self.accept()
