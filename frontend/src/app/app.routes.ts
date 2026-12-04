
import { Routes } from '@angular/router';

import { SparePartsComponent } from './spare-parts/spare-parts.component';

export const routes: Routes = [
  {
    path: 'spare-parts',
    component: SparePartsComponent
  },
  {
    path: '',
    redirectTo: '/spare-parts',
    pathMatch: 'full'
  }
];
