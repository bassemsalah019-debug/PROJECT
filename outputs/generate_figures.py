#!/usr/bin/env python3
"""
Generate all technical diagram images for the Seismic Fault Detection
graduation project presentation.
"""

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.patheffects as pe
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle, ArrowStyle, Polygon, Wedge
from matplotlib.collections import PatchCollection
import numpy as np
from mpl_toolkits.mplot3d import Axes3D
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import os

# ── Theme Constants ──────────────────────────────────────────────────
BG       = '#1a1a2e'
BG2      = '#16213e'
BG3      = '#0f3460'
FG       = '#e0e0e0'
FG2      = '#a0c4ff'
ACCENT1  = '#e94560'   # red/pink
ACCENT2  = '#00b4d8'   # cyan
ACCENT3  = '#f4a261'   # orange
ACCENT4  = '#2ec4b6'   # teal
ACCENT5  = '#7b2cbf'   # purple
ACCENT6  = '#f72585'   # magenta
GRID_C   = '#ffffff15'
DPI      = 300
FIGSIZE  = (10, 7)

OUT = (r'D:\ME\Projects 2026\Gradution Projects\updated\hermes'
       r'\seismic_fault_detection\outputs\presentation_figures')
os.makedirs(OUT, exist_ok=True)

TEXT_EFFECT = [pe.withStroke(linewidth=2, foreground='black')]

def dark_fig(figsize=FIGSIZE):
    fig, ax = plt.subplots(figsize=figsize, facecolor=BG)
    ax.set_facecolor(BG)
    return fig, ax

def dark_fig_3d(figsize=FIGSIZE):
    fig = plt.figure(figsize=figsize, facecolor=BG)
    ax = fig.add_subplot(111, projection='3d', facecolor=BG)
    return fig, ax

def style_ax(ax, title='', xlabel='', ylabel=''):
    ax.set_title(title, color=FG2, fontsize=16, fontweight='bold',
                 pad=12, path_effects=TEXT_EFFECT)
    ax.set_xlabel(xlabel, color=FG, fontsize=12)
    ax.set_ylabel(ylabel, color=FG, fontsize=12)
    ax.tick_params(colors=FG, labelsize=10)
    for spine in ax.spines.values():
        spine.set_color(FG2)

def save(fig, name):
    path = os.path.join(OUT, name)
    fig.savefig(path, dpi=DPI, bbox_inches='tight', facecolor=fig.get_facecolor(),
                pad_inches=0.2)
    plt.close(fig)
    print(f'  ✓ {name}')


# ══════════════════════════════════════════════════════════════════════
# 1. PETROLEUM SYSTEM
# ══════════════════════════════════════════════════════════════════════
def gen_petroleum_system():
    print('[1/11] petroleum_system.png')
    fig, ax = dark_fig()
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 7)
    ax.set_aspect('equal')
    ax.axis('off')
    ax.set_title('Petroleum System – Four Essential Elements',
                 color=FG2, fontsize=16, fontweight='bold', pad=10,
                 path_effects=TEXT_EFFECT)

    # cross-section layers
    layer_colors = ['#3a0ca3', '#4361ee', '#4895ef', '#4cc9f0', '#80ed99']
    layer_labels = ['Source Rock', 'Reservoir Rock', 'Seal / Trap', 'Overburden']
    layer_y = [0, 1.4, 2.8, 4.2, 5.6]
    layer_text = ['Source\nRock', '', 'Reservoir\nRock', 'Seal /\nTrap', '']

    for i in range(5):
        rect = FancyBboxPatch((0.3, layer_y[i]), 4.4, 1.3 if i < 4 else 1.4,
                               boxstyle='round,pad=0.05',
                               facecolor=layer_colors[i], edgecolor='white',
                               linewidth=1.2, alpha=0.85)
        ax.add_patch(rect)
        if i < 4:
            ax.text(2.5, layer_y[i] + 0.65, layer_labels[i], ha='center', va='center',
                    fontsize=11, fontweight='bold', color='white', path_effects=TEXT_EFFECT)

    # sedimentary layers wavy effect on right
    for yy in [1.4, 2.8, 4.2]:
        ax.plot([0.3, 4.7], [yy, yy], color='white', lw=0.8, ls='--', alpha=0.4)

    # Right side: 4 element boxes
    boxes = [
        ('1. Source Rock', 'Organic-rich rock\nwhere hydrocarbons\ngenerate', ACCENT1, 5.5),
        ('2. Migration', 'Hydrocarbons move\nupward through\npermeable paths', ACCENT3, 4.1),
        ('3. Reservoir', 'Porous & permeable\nrock that stores\nhydrocarbons', ACCENT2, 2.7),
        ('4. Seal / Trap', 'Impermeable cap\nprevents further\nupward migration', ACCENT4, 1.3),
    ]
    for label, desc, color, y in boxes:
        box = FancyBboxPatch((5.5, y), 4.0, 1.15, boxstyle='round,pad=0.1',
                              facecolor=color, edgecolor='white', linewidth=1.2, alpha=0.85)
        ax.add_patch(box)
        ax.text(7.5, y + 0.75, label, ha='center', va='center',
                fontsize=11, fontweight='bold', color='white', path_effects=TEXT_EFFECT)
        ax.text(7.5, y + 0.3, desc, ha='center', va='center',
                fontsize=8, color='white', path_effects=TEXT_EFFECT, linespacing=1.3)

    # Arrows connecting layers to boxes
    arrow_style = ArrowStyle('->', head_length=6, head_width=4)
    conns = [(2.8, 0.65, 5.5, 6.05), (2.5, 2.1, 5.5, 4.65),
             (2.5, 3.45, 5.5, 3.25), (2.5, 4.85, 5.5, 1.85)]
    for x1, y1, x2, y2 in conns:
        ax.annotate('', xy=(x2, y2), xytext=(x1, y1),
                     arrowprops=dict(arrowstyle='->', color='white', lw=1.5,
                                     connectionstyle='arc3,rad=0.1'))

    # Flow arrows on the left side
    for y in [1.1, 2.5, 3.9]:
        ax.annotate('', xy=(2.5, y + 1.5), xytext=(2.5, y + 0.1),
                     arrowprops=dict(arrowstyle='->', color=FG2, lw=2.0))

    save(fig, 'petroleum_system.png')


# ══════════════════════════════════════════════════════════════════════
# 2. FAULT GEOLOGY
# ══════════════════════════════════════════════════════════════════════
def gen_fault_geology():
    print('[2/11] fault_geology.png')
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 7), facecolor=BG)
    for ax in (ax1, ax2):
        ax.set_facecolor(BG)
        ax.set_xlim(0, 10)
        ax.set_ylim(0, 7)
        ax.set_aspect('equal')
        ax.axis('off')

    ax1.set_title('Before Faulting', color=FG2, fontsize=14, fontweight='bold',
                  path_effects=TEXT_EFFECT)
    ax2.set_title('After Faulting', color=ACCENT1, fontsize=14, fontweight='bold',
                  path_effects=TEXT_EFFECT)

    colors = ['#4361ee', '#f72585', '#2ec4b6', '#f4a261', '#7b2cbf', '#4cc9f0']

    # Before: continuous horizontal layers
    for i, c in enumerate(colors):
        y = 1.0 + i * 0.85
        ax1.fill_between([0.5, 9.5], y, y + 0.65, color=c, alpha=0.7)
        ax1.plot([0.5, 9.5], [y, y], color='white', lw=0.8, alpha=0.5)

    ax1.text(5, 0.3, 'Continuous Horizontal Reflectors', ha='center', va='center',
             fontsize=10, color=FG, path_effects=TEXT_EFFECT)

    # After: faulted layers
    fault_x = 4.5
    for i, c in enumerate(colors):
        y = 1.0 + i * 0.85
        # Left block (upthrown)
        y_left = y + i * 0.15
        ax2.fill_between([0.5, fault_x], y_left, y_left + 0.65, color=c, alpha=0.7)
        ax2.plot([0.5, fault_x], [y_left, y_left], color='white', lw=0.8, alpha=0.5)
        # Right block (downthrown)
        y_right = y - 0.5
        ax2.fill_between([fault_x, 9.5], y_right, y_right + 0.65, color=c, alpha=0.7)
        ax2.plot([fault_x, 9.5], [y_right, y_right], color='white', lw=0.8, alpha=0.5)

    # Fault plane
    ax2.plot([fault_x, fault_x], [0.5, 6.5], color=ACCENT1, lw=3, ls='--')
    ax2.annotate('Fault\nPlane', xy=(fault_x, 6.0), xytext=(fault_x + 0.8, 6.3),
                 fontsize=11, fontweight='bold', color=ACCENT1,
                 arrowprops=dict(arrowstyle='->', color=ACCENT1, lw=1.5),
                 path_effects=TEXT_EFFECT)

    # Displacement arrows
    ax2.annotate('', xy=(fault_x - 0.3, 5.0), xytext=(fault_x - 0.3, 4.0),
                 arrowprops=dict(arrowstyle='<->', color='yellow', lw=2))
    ax2.text(fault_x - 1.2, 4.5, 'Throw', ha='center', va='center',
             fontsize=9, color='yellow', fontweight='bold', path_effects=TEXT_EFFECT)

    # Labels
    ax2.text(2.0, 0.3, 'Upthrown\nBlock', ha='center', fontsize=10,
             color=FG, fontweight='bold', path_effects=TEXT_EFFECT)
    ax2.text(7.5, 0.3, 'Downthrown\nBlock', ha='center', fontsize=10,
             color=FG, fontweight='bold', path_effects=TEXT_EFFECT)

    fig.suptitle('Fault Displacement in Rock Layers', color=FG2, fontsize=16,
                 fontweight='bold', y=0.98, path_effects=TEXT_EFFECT)
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    save(fig, 'fault_geology.png')


# ══════════════════════════════════════════════════════════════════════
# 3. SEISMIC ACQUISITION
# ══════════════════════════════════════════════════════════════════════
def gen_seismic_acquisition():
    print('[3/11] seismic_acquisition.png')
    fig, ax = dark_fig()
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 7)
    ax.set_aspect('equal')
    ax.axis('off')
    ax.set_title('Seismic Data Acquisition', color=FG2, fontsize=16,
                 fontweight='bold', pad=10, path_effects=TEXT_EFFECT)

    # Surface
    ax.fill_between([0, 10], 1.5, 1.8, color='#4a4e69', alpha=0.8)
    ax.plot([0, 10], [1.5, 1.5], color='white', lw=2)
    ax.text(0.5, 1.65, 'Surface', fontsize=9, color='white', path_effects=TEXT_EFFECT)

    # Subsurface layers
    layer_depths = [1.5, 2.8, 4.1, 5.5]
    layer_colors = ['#3a0ca3', '#4361ee', '#4895ef', '#4cc9f0']
    layer_labels = ['Layer 1', 'Layer 2', 'Layer 3', 'Layer 4']
    for i in range(4):
        ax.fill_between([0, 10], layer_depths[i], layer_depths[i+1] if i < 3 else 7.0,
                        color=layer_colors[i], alpha=0.5)
        ax.plot([0, 10], [layer_depths[i], layer_depths[i]], color='white',
                lw=1, ls='--', alpha=0.4)

    # Source (vibroseis truck) on left
    source_x = 2.0
    ax.add_patch(FancyBboxPatch((source_x - 0.4, 1.5), 0.8, 0.5,
                                 boxstyle='round,pad=0.05',
                                 facecolor=ACCENT1, edgecolor='white', lw=1.5))
    ax.text(source_x, 1.75, 'Source', ha='center', va='center',
            fontsize=8, fontweight='bold', color='white', path_effects=TEXT_EFFECT)

    # Downgoing waves (curved lines)
    for angle in [-30, -15, 0, 15, 30]:
        xs = [source_x]
        ys = [2.0]
        for d in np.linspace(0, 3.5, 50):
            x = source_x + d * np.sin(np.radians(angle))
            y = 2.0 + d * np.cos(np.radians(angle))
            xs.append(x)
            ys.append(y)
        ax.plot(xs, ys, color=ACCENT2, lw=0.8, alpha=0.6)

    # Reflectors (bounced waves)
    for ly in [2.8, 4.1]:
        # Show reflection point
        rx = source_x + 0.5
        ax.plot(rx, ly, 'o', color='yellow', markersize=5)
        # Reflected waves going up
        for angle in [-20, 0, 20]:
            xs = [rx]
            ys = [ly]
            for d in np.linspace(0, 2.5, 30):
                x = rx + d * np.sin(np.radians(angle))
                y = ly - d * np.cos(np.radians(angle))
                if y > 1.5:
                    xs.append(x)
                    ys.append(y)
            ax.plot(xs, ys, color=ACCENT3, lw=0.8, alpha=0.5)

    # Receivers (geophones) on right
    recv_xs = [5.0, 5.8, 6.6, 7.4, 8.2]
    for rx in recv_xs:
        ax.add_patch(FancyBboxPatch((rx - 0.25, 1.5), 0.5, 0.4,
                                     boxstyle='round,pad=0.03',
                                     facecolor=ACCENT4, edgecolor='white', lw=1))
        ax.text(rx, 1.7, 'R', ha='center', va='center', fontsize=7,
                fontweight='bold', color='white', path_effects=TEXT_EFFECT)

    ax.text(6.6, 1.1, 'Receivers\n(Geophones)', ha='center', va='center',
            fontsize=9, color=ACCENT4, fontweight='bold', path_effects=TEXT_EFFECT)

    # Wave path labels
    ax.annotate('Downgoing\nWaves', xy=(source_x + 0.5, 3.5),
                xytext=(source_x - 1.5, 3.5),
                fontsize=9, color=ACCENT2, fontweight='bold',
                arrowprops=dict(arrowstyle='->', color=ACCENT2, lw=1.5),
                path_effects=TEXT_EFFECT)

    ax.annotate('Reflected\nWaves', xy=(6.5, 3.0),
                xytext=(8.0, 4.5),
                fontsize=9, color=ACCENT3, fontweight='bold',
                arrowprops=dict(arrowstyle='->', color=ACCENT3, lw=1.5),
                path_effects=TEXT_EFFECT)

    # Reflection points on layers
    for ly in [2.8, 4.1]:
        ax.text(9.2, ly, f'Reflector', ha='center', va='center',
                fontsize=8, color='yellow', fontweight='bold',
                path_effects=TEXT_EFFECT)

    save(fig, 'seismic_acquisition.png')


# ══════════════════════════════════════════════════════════════════════
# 4. SEISMIC CUBE
# ══════════════════════════════════════════════════════════════════════
def gen_seismic_cube():
    print('[4/11] seismic_cube.png')
    fig = plt.figure(figsize=FIGSIZE, facecolor=BG)
    ax = fig.add_subplot(111, projection='3d', facecolor=BG)

    # Cube vertices
    o = np.array([0, 0, 0])
    a = np.array([4, 0, 0])  # Crossline
    b = np.array([0, 4, 0])  # Inline
    c = np.array([0, 0, 4])  # Time/Depth

    verts = [
        [o, a, a+b, b],
        [o, a, a+c, c],
        [o, b, b+c, c],
        [a+b+c, a+b, a, a+c],
        [a+b+c, a+b, b, b+c],
        [a+b+c, a+c, c, b+c],
    ]

    faces = Poly3DCollection(verts, alpha=0.08, facecolor=ACCENT2, edgecolor=FG2, linewidths=1.5)
    ax.add_collection3d(faces)

    # Draw some "seismic slices" on faces
    # Inline slice (on the front face, varying x)
    np.random.seed(42)
    for zi in np.linspace(0.3, 3.7, 15):
        for xi in np.linspace(0.3, 3.7, 15):
            val = np.sin(xi * 2 + zi * 3) * 0.3 + np.random.randn() * 0.05
            color = ACCENT1 if abs(val) > 0.25 else ACCENT2
            ax.scatter(xi, 0, zi, c=color, s=8, alpha=0.4, depthshade=False)

    # Crossline slice (on side face)
    for zi in np.linspace(0.3, 3.7, 15):
        for yi in np.linspace(0.3, 3.7, 15):
            val = np.sin(yi * 2 + zi * 3) * 0.3 + np.random.randn() * 0.05
            color = ACCENT1 if abs(val) > 0.25 else ACCENT4
            ax.scatter(0, yi, zi, c=color, s=8, alpha=0.4, depthshade=False)

    # Bottom slice (time slice)
    for xi in np.linspace(0.3, 3.7, 12):
        for yi in np.linspace(0.3, 3.7, 12):
            val = np.sin(xi * 2 + yi * 3) * 0.3 + np.random.randn() * 0.05
            color = ACCENT1 if abs(val) > 0.25 else ACCENT3
            ax.scatter(xi, yi, 0, c=color, s=8, alpha=0.3, depthshade=False)

    # Axis labels with arrows
    ax.text(2, -0.5, -0.3, 'Crossline', color=FG2, fontsize=12, fontweight='bold')
    ax.text(-0.5, 2, -0.3, 'Inline', color=FG2, fontsize=12, fontweight='bold')
    ax.text(-0.5, -0.5, 2, 'Time / Depth', color=FG2, fontsize=12, fontweight='bold')

    ax.text(2, 0, 4.3, 'Inline Slice', color=ACCENT2, fontsize=9, ha='center')
    ax.text(4.3, 2, 0, 'Crossline Slice', color=ACCENT4, fontsize=9, ha='center')
    ax.text(2, 4.3, 0, 'Time Slice', color=ACCENT3, fontsize=9, ha='center')

    ax.set_xlim([-1, 5])
    ax.set_ylim([-1, 5])
    ax.set_zlim([-1, 5])
    ax.set_xlabel('')
    ax.set_ylabel('')
    ax.set_zlabel('')
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_zticks([])
    ax.xaxis.pane.fill = False
    ax.yaxis.pane.fill = False
    ax.zaxis.pane.fill = False
    ax.xaxis.pane.set_edgecolor('none')
    ax.yaxis.pane.set_edgecolor('none')
    ax.zaxis.pane.set_edgecolor('none')
    ax.view_init(elev=25, azim=-55)

    ax.set_title('3D Seismic Volume Cube', color=FG2, fontsize=16,
                 fontweight='bold', pad=10, path_effects=TEXT_EFFECT)
    save(fig, 'seismic_cube.png')


# ══════════════════════════════════════════════════════════════════════
# 5. CNN ARCHITECTURE
# ══════════════════════════════════════════════════════════════════════
def gen_cnn_architecture():
    print('[5/11] cnn_architecture.png')
    fig, ax = dark_fig(figsize=(12, 7))
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 8)
    ax.set_aspect('equal')
    ax.axis('off')
    ax.set_title('Convolutional Neural Network – How Convolution Works',
                 color=FG2, fontsize=16, fontweight='bold', pad=10,
                 path_effects=TEXT_EFFECT)

    # Input image block
    input_x, input_y = 0.5, 2.5
    input_w, input_h = 2.5, 3.0
    rect = FancyBboxPatch((input_x, input_y), input_w, input_h,
                           boxstyle='round,pad=0.05',
                           facecolor=ACCENT5, edgecolor='white', lw=2, alpha=0.7)
    ax.add_patch(rect)
    ax.text(input_x + input_w/2, input_y - 0.3, 'Input\nImage', ha='center',
            fontsize=10, color=FG, fontweight='bold', path_effects=TEXT_EFFECT)

    # Draw a grid on the input
    for i in range(5):
        for j in range(6):
            x = input_x + 0.1 + i * 0.48
            y = input_y + 0.1 + j * 0.47
            c = plt.cm.viridis(np.random.rand())
            ax.add_patch(Rectangle((x, y), 0.42, 0.4, facecolor=c, edgecolor='none', alpha=0.6))

    # Kernel sliding over input
    kernel_x = input_x + 0.8
    kernel_y = input_y + 1.0
    kernel_size = 1.4
    ax.add_patch(Rectangle((kernel_x, kernel_y), kernel_size, kernel_size,
                            facecolor='none', edgecolor=ACCENT1, lw=2.5, ls='--'))
    ax.text(kernel_x + kernel_size/2, kernel_y + kernel_size/2, '3×3\nKernel',
            ha='center', va='center', fontsize=9, color=ACCENT1, fontweight='bold',
            path_effects=TEXT_EFFECT)

    # Arrow: input → conv
    ax.annotate('', xy=(4.5, 4.0), xytext=(3.2, 4.0),
                arrowprops=dict(arrowstyle='->', color='white', lw=2))
    ax.text(3.85, 4.35, 'Conv', ha='center', fontsize=9, color=FG2, path_effects=TEXT_EFFECT)

    # Feature maps (3 blocks)
    fm_x = 4.8
    fm_colors = [ACCENT2, ACCENT4, ACCENT3]
    fm_labels = ['Feature\nMap 1', 'Feature\nMap 2', 'Feature\nMap 3']
    for i, (fc, fl) in enumerate(zip(fm_colors, fm_labels)):
        y = 2.2 + i * 1.8
        rect = FancyBboxPatch((fm_x, y), 2.0, 1.5,
                               boxstyle='round,pad=0.05',
                               facecolor=fc, edgecolor='white', lw=1.5, alpha=0.6)
        ax.add_patch(rect)
        ax.text(fm_x + 1.0, y + 0.75, fl, ha='center', va='center',
                fontsize=9, color='white', fontweight='bold', path_effects=TEXT_EFFECT)

    # Arrow to pooling
    ax.annotate('', xy=(8.0, 4.0), xytext=(7.0, 4.0),
                arrowprops=dict(arrowstyle='->', color='white', lw=2))
    ax.text(7.5, 4.35, 'Pool', ha='center', fontsize=9, color=FG2, path_effects=TEXT_EFFECT)

    # Pooled features (smaller)
    for i, fc in enumerate(fm_colors):
        y = 2.7 + i * 1.3
        rect = FancyBboxPatch((8.2, y), 1.3, 1.0,
                               boxstyle='round,pad=0.05',
                               facecolor=fc, edgecolor='white', lw=1.5, alpha=0.6)
        ax.add_patch(rect)

    # Hierarchical features diagram at bottom
    hier_y = 0.3
    hier_items = [
        (2.0, 'Edges', ACCENT1, '▁▂▃'),
        (5.5, 'Textures', ACCENT2, '▓▒░▓'),
        (9.0, 'Objects', ACCENT3, '{ }'),
    ]
    for x, label, color, icon in hier_items:
        rect = FancyBboxPatch((x - 1.0, hier_y), 2.0, 1.2,
                               boxstyle='round,pad=0.08',
                               facecolor=color, edgecolor='white', lw=1.5, alpha=0.8)
        ax.add_patch(rect)
        ax.text(x, hier_y + 0.7, label, ha='center', va='center',
                fontsize=11, fontweight='bold', color='white', path_effects=TEXT_EFFECT)
        ax.text(x, hier_y + 0.3, icon, ha='center', va='center',
                fontsize=9, color='white')

    # Arrows between hierarchy
    for x in [3.5, 7.0]:
        ax.annotate('', xy=(x + 1.0, hier_y + 0.6), xytext=(x, hier_y + 0.6),
                    arrowprops=dict(arrowstyle='->', color='white', lw=2))

    ax.text(5.5, hier_y + 1.4, 'Hierarchical Feature Learning',
            ha='center', fontsize=11, color=FG2, fontweight='bold', path_effects=TEXT_EFFECT)

    # Annotations on right
    ax.text(10.5, 5.5, 'Each convolution\nlayer learns\nincreasingly\ncomplex features',
            ha='center', va='center', fontsize=10, color=FG,
            bbox=dict(boxstyle='round,pad=0.4', facecolor=BG3, edgecolor=FG2, alpha=0.8),
            path_effects=TEXT_EFFECT)

    save(fig, 'cnn_architecture.png')


# ══════════════════════════════════════════════════════════════════════
# 6. U-NET ARCHITECTURE
# ══════════════════════════════════════════════════════════════════════
def gen_unet_architecture():
    print('[6/11] unet_architecture.png')
    fig, ax = dark_fig(figsize=(14, 7))
    ax.set_xlim(-1, 15)
    ax.set_ylim(-1, 8)
    ax.set_aspect('equal')
    ax.axis('off')
    ax.set_title('U-Net Architecture for Fault Detection',
                 color=FG2, fontsize=16, fontweight='bold', pad=10,
                 path_effects=TEXT_EFFECT)

    # Encoder blocks (contracting path)
    encoder = [
        (1.0, 16, '128³', ACCENT2),
        (3.0, 32, '64³',  ACCENT4),
        (5.0, 64, '32³',  ACCENT3),
        (7.0, 128, '16³', ACCENT6),
    ]
    bottleneck = (9.0, 256, '8³', ACCENT5)
    decoder = [
        (11.0, 128, '16³', ACCENT6),
        (13.0, 64,  '32³', ACCENT3),
    ]

    block_height = 4.0
    block_width = 1.4
    y_center = 3.5

    def draw_block(x, channels, spatial, color, label_side='left'):
        h = block_height * (channels / 256) ** 0.3 + 1.0
        y = y_center - h/2
        rect = FancyBboxPatch((x, y), block_width, h,
                               boxstyle='round,pad=0.08',
                               facecolor=color, edgecolor='white', lw=2, alpha=0.85)
        ax.add_patch(rect)
        ax.text(x + block_width/2, y + h - 0.3, f'{channels}ch',
                ha='center', va='center', fontsize=8, fontweight='bold',
                color='white', path_effects=TEXT_EFFECT)
        ax.text(x + block_width/2, y + 0.3, spatial,
                ha='center', va='center', fontsize=7,
                color='white', path_effects=TEXT_EFFECT)
        return y + h/2

    # Draw encoder
    prev_x = None
    for x, ch, sp, col in encoder:
        draw_block(x, ch, sp, col)
        if prev_x is not None:
            ax.annotate('', xy=(x, y_center), xytext=(prev_x + block_width, y_center),
                        arrowprops=dict(arrowstyle='->', color='white', lw=1.5))
        prev_x = x

    # Bottleneck
    bx, bch, bsp, bcol = bottleneck
    draw_block(bx, bch, bsp, bcol)
    ax.annotate('', xy=(bx, y_center), xytext=(prev_x + block_width, y_center),
                arrowprops=dict(arrowstyle='->', color='white', lw=1.5))

    # Decoder (right side, mirror)
    decoder_blocks = [
        (11.0, 128, '16³', ACCENT6),
        (13.0, 64,  '32³', ACCENT3),
        (15.0, 32,  '64³', ACCENT4),  # add more
        (17.0, 16,  '128³', ACCENT2),  # output
    ]
    # Adjust xlim
    ax.set_xlim(-1, 19)
    prev_x = bx + block_width
    for x, ch, sp, col in decoder_blocks:
        draw_block(x, ch, sp, col)
        ax.annotate('', xy=(x, y_center), xytext=(prev_x, y_center),
                    arrowprops=dict(arrowstyle='->', color='white', lw=1.5))
        prev_x = x + block_width

    # Skip connections (dashed arrows going over the top)
    skip_pairs = [
        (encoder[0], decoder_blocks[-1], 7.0),
        (encoder[1], decoder_blocks[-2], 6.2),
        (encoder[2], decoder_blocks[-3], 5.4),
        (encoder[3], decoder_blocks[-4], 4.6),
    ]
    for (enc_x, enc_ch, _, enc_col), (dec_x, dec_ch, _, _), top_y in skip_pairs:
        ax.annotate('',
                    xy=(dec_x, y_center + 0.5),
                    xytext=(enc_x + block_width, y_center + 0.5),
                    arrowprops=dict(arrowstyle='->', color='yellow', lw=1.5,
                                    ls='--', connectionstyle=f'arc3,rad=-0.3'))
        ax.text((enc_x + block_width + dec_x) / 2, top_y, f'Skip ({enc_ch}→{dec_ch})',
                ha='center', va='center', fontsize=7, color='yellow',
                path_effects=TEXT_EFFECT)

    # Labels
    ax.text(4.0, 0.3, 'Encoder (Contracting Path)', ha='center', fontsize=11,
            color=ACCENT2, fontweight='bold', path_effects=TEXT_EFFECT)
    ax.text(9.0, 0.3, 'Bottleneck', ha='center', fontsize=11,
            color=ACCENT5, fontweight='bold', path_effects=TEXT_EFFECT)
    ax.text(14.0, 0.3, 'Decoder (Expanding Path)', ha='center', fontsize=11,
            color=ACCENT6, fontweight='bold', path_effects=TEXT_EFFECT)

    # Max pooling arrows down between encoder blocks
    for i in range(len(encoder) - 1):
        x = encoder[i][0] + block_width + 0.3
        ax.annotate('', xy=(encoder[i+1][0] - 0.3, y_center - 0.3),
                    xytext=(x, y_center - 0.3),
                    arrowprops=dict(arrowstyle='->', color=FG, lw=1, ls=':'))

    # Spatial dimension flow
    dims = '128 → 64 → 32 → 16 → 8 → 16 → 32 → 64 → 128'
    ax.text(9.0, -0.7, f'Spatial Dimensions: {dims}',
            ha='center', fontsize=10, color=FG2, fontweight='bold',
            path_effects=TEXT_EFFECT)

    save(fig, 'unet_architecture.png')


# ══════════════════════════════════════════════════════════════════════
# 7. LOSS FUNCTION
# ══════════════════════════════════════════════════════════════════════
def gen_loss_function():
    print('[7/11] loss_function.png')
    fig, ax = dark_fig(figsize=(12, 7))
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 8)
    ax.set_aspect('equal')
    ax.axis('off')
    ax.set_title('Combined BCE + Dice Loss Function',
                 color=FG2, fontsize=16, fontweight='bold', pad=10,
                 path_effects=TEXT_EFFECT)

    # Main formula box
    formula = r'$\mathcal{L}_{total} = 0.5 \times \mathcal{L}_{BCE}(pos\_weight=10) + 0.5 \times (1 - Dice)$'
    ax.text(6, 7.2, formula, ha='center', va='center', fontsize=14,
            color='white', fontweight='bold',
            bbox=dict(boxstyle='round,pad=0.5', facecolor=ACCENT5, edgecolor='white', lw=2, alpha=0.9),
            path_effects=TEXT_EFFECT)

    # BCE section (left)
    ax.add_patch(FancyBboxPatch((0.5, 1.0), 5.0, 4.5,
                                 boxstyle='round,pad=0.15',
                                 facecolor=BG2, edgecolor=ACCENT2, lw=2, alpha=0.9))
    ax.text(3, 5.1, 'Binary Cross-Entropy (BCE)', ha='center', fontsize=12,
            fontweight='bold', color=ACCENT2, path_effects=TEXT_EFFECT)
    ax.text(3, 4.5, 'Per-Voxel Classification', ha='center', fontsize=10,
            color=FG2, path_effects=TEXT_EFFECT)

    # Show voxel grid for BCE
    for i in range(5):
        for j in range(5):
            x = 1.0 + i * 0.7
            y = 1.5 + j * 0.7
            if np.random.rand() > 0.7:
                c = ACCENT1  # fault
                label = '1'
            else:
                c = BG3
                label = '0'
            ax.add_patch(Rectangle((x, y), 0.6, 0.6, facecolor=c,
                                    edgecolor='white', lw=0.8, alpha=0.8))
            ax.text(x + 0.3, y + 0.3, label, ha='center', va='center',
                    fontsize=7, color='white')

    ax.text(3, 1.05, 'Each voxel independently\nclassified as fault (1) or not (0)',
            ha='center', fontsize=8, color=FG, path_effects=TEXT_EFFECT)
    ax.text(3, 0.55, 'pos_weight=10 → fault voxels weighted 10×',
            ha='center', fontsize=9, color=ACCENT1, fontweight='bold',
            path_effects=TEXT_EFFECT)

    # Dice section (right)
    ax.add_patch(FancyBboxPatch((6.5, 1.0), 5.0, 4.5,
                                 boxstyle='round,pad=0.15',
                                 facecolor=BG2, edgecolor=ACCENT3, lw=2, alpha=0.9))
    ax.text(9, 5.1, 'Dice Loss', ha='center', fontsize=12,
            fontweight='bold', color=ACCENT3, path_effects=TEXT_EFFECT)
    ax.text(9, 4.5, 'Regional Overlap', ha='center', fontsize=10,
            color=FG2, path_effects=TEXT_EFFECT)

    # Dice formula
    dice_formula = r'$Dice = \frac{2 \sum p_i g_i}{\sum p_i + \sum g_i}$'
    ax.text(9, 3.8, dice_formula, ha='center', fontsize=14, color='white',
            path_effects=TEXT_EFFECT)

    # Show two overlapping circles (Venn diagram)
    from matplotlib.patches import Circle
    c1 = Circle((8.2, 2.2), 0.9, facecolor=ACCENT2, alpha=0.5, edgecolor='white', lw=1.5)
    c2 = Circle((9.8, 2.2), 0.9, facecolor=ACCENT1, alpha=0.5, edgecolor='white', lw=1.5)
    ax.add_patch(c1)
    ax.add_patch(c2)
    ax.text(8.2, 2.2, 'Pred', ha='center', fontsize=8, color='white', path_effects=TEXT_EFFECT)
    ax.text(9.8, 2.2, 'GT', ha='center', fontsize=8, color='white', path_effects=TEXT_EFFECT)
    ax.text(9.0, 2.2, '∩', ha='center', fontsize=14, color='yellow', fontweight='bold',
            path_effects=TEXT_EFFECT)
    ax.text(9, 1.0, 'Measures whole-region overlap\n(robust to class imbalance)',
            ha='center', fontsize=8, color=FG, path_effects=TEXT_EFFECT)

    # Plus sign between
    ax.text(6, 3.25, '+', ha='center', va='center', fontsize=28,
            color='white', fontweight='bold', path_effects=TEXT_EFFECT)

    # Equal sign
    ax.text(6, 0.5, '=', ha='center', va='center', fontsize=20,
            color='white', fontweight='bold', path_effects=TEXT_EFFECT)

    # Total box
    ax.text(6, -0.1, 'Combined Loss: handles both per-voxel accuracy AND regional overlap',
            ha='center', fontsize=10, color=FG2, fontweight='bold',
            bbox=dict(boxstyle='round,pad=0.3', facecolor=BG3, edgecolor=FG2, alpha=0.8),
            path_effects=TEXT_EFFECT)

    ax.set_ylim(-0.5, 8)
    save(fig, 'loss_function.png')


# ══════════════════════════════════════════════════════════════════════
# 8. SLIDING WINDOW
# ══════════════════════════════════════════════════════════════════════
def gen_sliding_window():
    print('[8/11] sliding_window.png')
    fig, axes = plt.subplots(1, 3, figsize=(14, 7), facecolor=BG)
    for ax in axes:
        ax.set_facecolor(BG)
        ax.set_xlim(0, 10)
        ax.set_ylim(0, 10)
        ax.set_aspect('equal')
        ax.axis('off')

    # Panel 1: Large volume with patches
    ax = axes[0]
    ax.set_title('1. Extract Patches', color=FG2, fontsize=13, fontweight='bold',
                 path_effects=TEXT_EFFECT)
    # Big volume
    rect = FancyBboxPatch((1, 1), 8, 8, boxstyle='round,pad=0.1',
                           facecolor=BG3, edgecolor=FG2, lw=2, alpha=0.6)
    ax.add_patch(rect)
    ax.text(5, 5, 'Large\nSeismic\nVolume', ha='center', va='center',
            fontsize=11, color=FG, alpha=0.5, path_effects=TEXT_EFFECT)

    # Overlay patches
    patch_positions = [(2, 6), (5, 6), (3, 3.5), (6, 3.5), (4.5, 1.5)]
    for px, py in patch_positions:
        p = FancyBboxPatch((px, py), 2.5, 2.5, boxstyle='round,pad=0.05',
                            facecolor=ACCENT2, edgecolor='yellow', lw=1.5, alpha=0.4)
        ax.add_patch(p)
        ax.text(px + 1.25, py + 1.25, '128³', ha='center', va='center',
                fontsize=7, color='white', fontweight='bold', path_effects=TEXT_EFFECT)

    ax.text(5, 0.3, 'Overlapping patches\nstride < 128', ha='center',
            fontsize=9, color=ACCENT3, path_effects=TEXT_EFFECT)

    # Panel 2: Model processing
    ax = axes[1]
    ax.set_title('2. Process Through Model', color=FG2, fontsize=13, fontweight='bold',
                 path_effects=TEXT_EFFECT)

    # Input patch
    rect = FancyBboxPatch((1, 3.5), 2.5, 3, boxstyle='round,pad=0.08',
                           facecolor=ACCENT2, edgecolor='white', lw=2, alpha=0.7)
    ax.add_patch(rect)
    ax.text(2.25, 5, 'Input\nPatch\n128³', ha='center', va='center',
            fontsize=10, color='white', fontweight='bold', path_effects=TEXT_EFFECT)

    # U-Net model box
    rect = FancyBboxPatch((4.2, 2.5), 2.0, 5, boxstyle='round,pad=0.1',
                           facecolor=ACCENT5, edgecolor='white', lw=2, alpha=0.8)
    ax.add_patch(rect)
    ax.text(5.25, 5, 'U-Net\nModel', ha='center', va='center',
            fontsize=11, color='white', fontweight='bold', path_effects=TEXT_EFFECT)

    # Output patch
    rect = FancyBboxPatch((7, 3.5), 2.5, 3, boxstyle='round,pad=0.08',
                           facecolor=ACCENT1, edgecolor='white', lw=2, alpha=0.7)
    ax.add_patch(rect)
    ax.text(8.25, 5, 'Output\nPatch\n128³', ha='center', va='center',
            fontsize=10, color='white', fontweight='bold', path_effects=TEXT_EFFECT)

    # Arrows
    ax.annotate('', xy=(4.1, 5), xytext=(3.6, 5),
                arrowprops=dict(arrowstyle='->', color='white', lw=2))
    ax.annotate('', xy=(6.9, 5), xytext=(6.3, 5),
                arrowprops=dict(arrowstyle='->', color='white', lw=2))

    ax.text(5.25, 1.5, 'Each patch independently\nprocessed through the model',
            ha='center', fontsize=9, color=FG, path_effects=TEXT_EFFECT)

    # Panel 3: Gaussian blending
    ax = axes[2]
    ax.set_title('3. Gaussian Blend', color=FG2, fontsize=13, fontweight='bold',
                 path_effects=TEXT_EFFECT)

    # Big output volume
    rect = FancyBboxPatch((1, 1), 8, 8, boxstyle='round,pad=0.1',
                           facecolor=BG3, edgecolor=FG2, lw=2, alpha=0.6)
    ax.add_patch(rect)

    # Show blended patches fading
    for i in range(3):
        for j in range(3):
            x = 1.5 + i * 2.5
            y = 1.5 + j * 2.5
            # Gaussian-like gradient
            xx = np.linspace(x, x + 2.2, 20)
            yy = np.linspace(y, y + 2.2, 20)
            alpha = 0.3 + 0.2 * (1 - abs(i - 1) * 0.3) * (1 - abs(j - 1) * 0.3)
            p = FancyBboxPatch((x, y), 2.2, 2.2, boxstyle='round,pad=0.05',
                                facecolor=ACCENT1, edgecolor='none', alpha=alpha)
            ax.add_patch(p)

    # Gaussian weight illustration
    ax.text(5, 5, 'Gaussian\nWeighted\nBlending', ha='center', va='center',
            fontsize=11, color='white', fontweight='bold', path_effects=TEXT_EFFECT)

    ax.text(5, 0.3, 'Smooth transition at patch boundaries\neliminates seam artifacts',
            ha='center', fontsize=9, color=ACCENT3, path_effects=TEXT_EFFECT)

    fig.suptitle('Sliding Window Inference', color=FG2, fontsize=17,
                 fontweight='bold', y=0.98, path_effects=TEXT_EFFECT)
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    save(fig, 'sliding_window.png')


# ══════════════════════════════════════════════════════════════════════
# 9. PIPELINE OVERVIEW
# ══════════════════════════════════════════════════════════════════════
def gen_pipeline_overview():
    print('[9/11] pipeline_overview.png')
    fig, ax = dark_fig(figsize=(12, 8))
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 9)
    ax.set_aspect('equal')
    ax.axis('off')
    ax.set_title('Reproduce → Evaluate → Deploy Pipeline',
                 color=FG2, fontsize=16, fontweight='bold', pad=10,
                 path_effects=TEXT_EFFECT)

    # Three main pipeline stages
    stages = [
        (2.0, 6.5, 'REPRODUCE', 'Implement published\nmethod from scratch', ACCENT2),
        (6.0, 6.5, 'EVALUATE', 'Systematic testing\n& ablation studies', ACCENT3),
        (10.0, 6.5, 'DEPLOY', 'Domain adaptation\n& real-world deployment', ACCENT1),
    ]

    for x, y, title, desc, color in stages:
        # Main box
        rect = FancyBboxPatch((x - 1.5, y - 1.0), 3.0, 2.0,
                               boxstyle='round,pad=0.15',
                               facecolor=color, edgecolor='white', lw=2.5, alpha=0.9)
        ax.add_patch(rect)
        ax.text(x, y + 0.5, title, ha='center', va='center',
                fontsize=13, fontweight='bold', color='white', path_effects=TEXT_EFFECT)
        ax.text(x, y - 0.2, desc, ha='center', va='center',
                fontsize=8, color='white', path_effects=TEXT_EFFECT)

    # Arrows between stages
    for x in [3.7, 7.7]:
        ax.annotate('', xy=(x + 1.0, 6.5), xytext=(x, 6.5),
                    arrowprops=dict(arrowstyle='->', color='white', lw=3))

    # Case A: Steel Surface (top)
    ax.text(6, 4.8, 'Case Studies', ha='center', fontsize=13,
            color=FG2, fontweight='bold', path_effects=TEXT_EFFECT)

    # Case A box
    case_a = FancyBboxPatch((0.5, 3.0), 5.0, 1.5,
                             boxstyle='round,pad=0.12',
                             facecolor=BG2, edgecolor=ACCENT4, lw=2, alpha=0.9)
    ax.add_patch(case_a)
    ax.text(3, 4.1, 'Case A: Steel Surface Defect Detection',
            ha='center', fontsize=11, fontweight='bold', color=ACCENT4,
            path_effects=TEXT_EFFECT)
    ax.text(3, 3.4, '• Reproduce segmentation model\n• Evaluate on steel defect dataset\n• Test domain adaptation methods',
            ha='center', fontsize=8, color=FG, path_effects=TEXT_EFFECT, linespacing=1.5)

    # Case B box
    case_b = FancyBboxPatch((6.5, 3.0), 5.0, 1.5,
                             boxstyle='round,pad=0.12',
                             facecolor=BG2, edgecolor=ACCENT1, lw=2, alpha=0.9)
    ax.add_patch(case_b)
    ax.text(9, 4.1, 'Case B: Seismic Fault Detection',
            ha='center', fontsize=11, fontweight='bold', color=ACCENT1,
            path_effects=TEXT_EFFECT)
    ax.text(9, 3.4, '• Reproduce U-Net fault detector\n• Evaluate on F3 & Penobscot data\n• Deploy with domain adaptation',
            ha='center', fontsize=8, color=FG, path_effects=TEXT_EFFECT, linespacing=1.5)

    # Arrows from pipeline to cases
    ax.annotate('', xy=(3, 4.6), xytext=(2, 5.4),
                arrowprops=dict(arrowstyle='->', color=ACCENT4, lw=1.5))
    ax.annotate('', xy=(9, 4.6), xytext=(10, 5.4),
                arrowprops=dict(arrowstyle='->', color=ACCENT1, lw=1.5))

    # Key findings at bottom
    findings = [
        (2, 1.8, '✓ Faithful reproduction\n✓ Comprehensive evaluation', ACCENT4),
        (6, 1.8, '✓ Ablation studies\n✓ Cross-domain testing', ACCENT3),
        (10, 1.8, '⚠ Domain gap identified\n✗ AdaBN fails on seismic', ACCENT1),
    ]
    for x, y, text, color in findings:
        ax.text(x, y, text, ha='center', va='center', fontsize=8,
                color=color, fontweight='bold',
                bbox=dict(boxstyle='round,pad=0.3', facecolor=BG, edgecolor=color, lw=1),
                path_effects=TEXT_EFFECT)

    ax.text(6, 0.5, 'Framework: systematic approach from reproduction through evaluation to deployment',
            ha='center', fontsize=10, color=FG2, fontweight='bold', path_effects=TEXT_EFFECT)

    save(fig, 'pipeline_overview.png')


# ══════════════════════════════════════════════════════════════════════
# 10. DOMAIN GAP
# ══════════════════════════════════════════════════════════════════════
def gen_domain_gap():
    print('[10/11] domain_gap.png')
    fig, axes = plt.subplots(1, 3, figsize=(14, 7), facecolor=BG)

    for ax in axes:
        ax.set_facecolor(BG)

    fig.suptitle('Domain Gap: Synthetic vs Real Seismic Data',
                 color=FG2, fontsize=16, fontweight='bold', y=0.98,
                 path_effects=TEXT_EFFECT)

    # Panel 1: Synthetic data
    ax = axes[0]
    ax.set_title('Synthetic Training Data', color=ACCENT2, fontsize=12,
                 fontweight='bold', path_effects=TEXT_EFFECT)
    np.random.seed(42)
    synthetic = np.random.randn(100, 100) * 0.5
    synthetic[40:60, :] += 0.3
    ax.imshow(synthetic, cmap='seismic', aspect='auto', alpha=0.8)
    ax.text(50, 95, 'Gaussian-like distribution\nLow kurtosis ≈ 0', ha='center',
            fontsize=9, color='white', fontweight='bold',
            bbox=dict(facecolor='black', alpha=0.7, edgecolor=ACCENT2, pad=3),
            path_effects=TEXT_EFFECT)
    ax.set_xlabel('Trace', color=FG, fontsize=10)
    ax.set_ylabel('Time Sample', color=FG, fontsize=10)
    ax.tick_params(colors=FG, labelsize=8)

    # Panel 2: Real data - F3
    ax = axes[1]
    ax.set_title('F3 Block (Real)', color=ACCENT3, fontsize=12,
                 fontweight='bold', path_effects=TEXT_EFFECT)
    f3 = np.random.standard_t(3, (100, 100)) * 0.5
    f3[45:55, :] += np.random.randn(10, 100) * 0.8
    ax.imshow(f3, cmap='seismic', aspect='auto', alpha=0.8)
    ax.text(50, 95, 'Heavy-tailed distribution\nKurtosis = 5.6', ha='center',
            fontsize=9, color='white', fontweight='bold',
            bbox=dict(facecolor='black', alpha=0.7, edgecolor=ACCENT3, pad=3),
            path_effects=TEXT_EFFECT)
    ax.set_xlabel('Trace', color=FG, fontsize=10)
    ax.tick_params(colors=FG, labelsize=8)

    # Panel 3: Real data - Penobscot
    ax = axes[2]
    ax.set_title('Penobscot (Real)', color=ACCENT1, fontsize=12,
                 fontweight='bold', path_effects=TEXT_EFFECT)
    penob = np.random.standard_t(1.5, (100, 100)) * 0.3
    penob[30:70, :] += np.random.randn(40, 100) * 1.5
    ax.imshow(penob, cmap='seismic', aspect='auto', alpha=0.8)
    ax.text(50, 95, 'Very heavy-tailed distribution\nKurtosis = 35.9', ha='center',
            fontsize=9, color='white', fontweight='bold',
            bbox=dict(facecolor='black', alpha=0.7, edgecolor=ACCENT1, pad=3),
            path_effects=TEXT_EFFECT)
    ax.set_xlabel('Trace', color=FG, fontsize=10)
    ax.tick_params(colors=FG, labelsize=8)

    # Domain gap arrow
    fig.text(0.33, 0.42, '⟶', fontsize=40, color='yellow', ha='center',
             fontweight='bold')
    fig.text(0.33, 0.36, 'Domain\nGap', fontsize=12, color='yellow', ha='center',
             fontweight='bold', path_effects=TEXT_EFFECT)

    fig.text(0.66, 0.42, '⟶', fontsize=40, color='yellow', ha='center',
             fontweight='bold')
    fig.text(0.66, 0.36, 'Domain\nGap', fontsize=12, color='yellow', ha='center',
             fontweight='bold', path_effects=TEXT_EFFECT)

    # Bottom annotation
    fig.text(0.5, 0.08,
             'Statistics differ significantly between synthetic and real data → models trained on synthetic data\n'
             'may fail when applied to real seismic volumes without domain adaptation.',
             ha='center', fontsize=10, color=FG2, style='italic', path_effects=TEXT_EFFECT)

    fig.tight_layout(rect=[0, 0.12, 1, 0.93])
    save(fig, 'domain_gap.png')


# ══════════════════════════════════════════════════════════════════════
# 11. ADABN FAILURE
# ══════════════════════════════════════════════════════════════════════
def gen_adabn_failure():
    print('[11/11] adabn_failure.png')
    fig, ax = dark_fig(figsize=(10, 7))

    # Data
    methods = ['Normal\nDetection', 'AdaBN\nAdaptation']
    values = [0.02, 10.6]
    colors_bar = [ACCENT2, ACCENT1]

    bars = ax.bar(methods, values, color=colors_bar, width=0.5,
                  edgecolor='white', linewidth=2, alpha=0.9)

    # Add value labels on bars
    for bar, val in zip(bars, values):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.3,
                f'{val}%', ha='center', va='bottom', fontsize=18,
                fontweight='bold', color='white', path_effects=TEXT_EFFECT)

    # Annotate the catastrophic failure
    ax.annotate('CATASTROPHIC\nFAILURE!', xy=(1, 10.6), xytext=(1.8, 12),
                fontsize=14, fontweight='bold', color=ACCENT1,
                arrowprops=dict(arrowstyle='->', color=ACCENT1, lw=2.5),
                path_effects=TEXT_EFFECT)

    ax.annotate('~530× worse', xy=(0.5, 5), xytext=(1.5, 7),
                fontsize=12, fontweight='bold', color='yellow',
                arrowprops=dict(arrowstyle='->', color='yellow', lw=2),
                path_effects=TEXT_EFFECT)

    ax.set_ylabel('% of Voxels Classified as Fault', color=FG, fontsize=13, fontweight='bold')
    ax.set_title('AdaBN Catastrophic Failure on Seismic Data',
                 color=FG2, fontsize=16, fontweight='bold', pad=15,
                 path_effects=TEXT_EFFECT)

    ax.tick_params(colors=FG, labelsize=12)
    ax.set_ylim(0, 16)
    for spine in ax.spines.values():
        spine.set_color(FG2)

    # Add grid
    ax.yaxis.grid(True, color=GRID_C, linestyle='--', alpha=0.5)
    ax.set_axisbelow(True)

    # Context box
    ax.text(0.5, 13.5, 'Expected fault voxels: ~0.1-0.5%\n'
            'Normal model: 0.02% → reasonable\n'
            'AdaBN: 10.6% → 21-106× over-detection',
            fontsize=9, color=FG,
            bbox=dict(boxstyle='round,pad=0.5', facecolor=BG3, edgecolor=FG2, alpha=0.8),
            path_effects=TEXT_EFFECT)

    # Bottom explanation
    ax.text(0.5, -2.5, 'AdaBN updates batch normalization statistics using target domain data.\n'
            'For seismic data with extreme distribution differences (high kurtosis),\n'
            'this causes the model to drastically over-predict faults.',
            ha='left', fontsize=9, color=FG2, style='italic', path_effects=TEXT_EFFECT)

    ax.set_ylim(-3, 16)
    save(fig, 'adabn_failure.png')


# ══════════════════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════════════════
if __name__ == '__main__':
    print(f'Output directory: {OUT}')
    print(f'DPI: {DPI}, Figure size: {FIGSIZE}')
    print('=' * 50)

    gen_petroleum_system()
    gen_fault_geology()
    gen_seismic_acquisition()
    gen_seismic_cube()
    gen_cnn_architecture()
    gen_unet_architecture()
    gen_loss_function()
    gen_sliding_window()
    gen_pipeline_overview()
    gen_domain_gap()
    gen_adabn_failure()

    print('=' * 50)
    print('All 11 figures generated successfully!')
