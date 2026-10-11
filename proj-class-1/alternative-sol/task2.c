#include <stdio.h>
#include <stdlib.h>

#define VERTICES 5

typedef struct {
    int prec;
    int next;
} arc;

typedef struct {
    int x;
    int y;
} pos;

int vertices[VERTICES];

FILE *file;

int main() {

    pos positions[VERTICES] = {
        {50, 100},
        {150, 100},
        {250, 100},
        {350, 100},
        {450, 100}
    };

    arc arcs[VERTICES - 1] = {
        {0, 1},
        {1, 2},
        {2, 3},
        {3, 4}
    };

    for (int i = 0; i < VERTICES - 1; i++) {
            printf("%d -> %d\n", arcs[i].prec, arcs[i].next);
    }

    file = fopen("output.svg", "w");

    if (file == NULL) {
        printf("Error opening file.\n");
        return 1;
    }
    
    
    fprintf(file, "<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"600\" height=\"200\">\n");

    for (int i = 0; i < VERTICES - 1; i++) {
        fprintf(file, "<line x1=\"%d\" y1=\"%d\" x2=\"%d\" y2=\"%d\" stroke=\"white\" stroke-width=\"2\" />\n",
                positions[arcs[i].prec].x, positions[arcs[i].prec].y,
                positions[arcs[i].next].x, positions[arcs[i].next].y);
    }

    for (int i = 0; i < VERTICES; i++) {
        fprintf(file, "<circle cx=\"%d\" cy=\"%d\" r=\"20\" fill=\"lightblue\" stroke=\"black\" stroke-width=\"2\" />\n",
                positions[i].x, positions[i].y);
        fprintf(file, "<text x=\"%d\" y=\"%d\" text-anchor=\"middle\" alignment-baseline=\"central\" font-size=\"12\">%d</text>\n",
                positions[i].x, positions[i].y + 4, i);
    }

    fprintf(file, "</svg>\n");
    fclose(file);

    return 0;
}


