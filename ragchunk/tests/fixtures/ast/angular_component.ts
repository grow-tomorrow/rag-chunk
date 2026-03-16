import { Component, Injectable, NgModule } from '@angular/core';

@Component({
  selector: 'app-user',
  template: '<div>{{ user.name }}</div>'
})
export class UserComponent {
  user = { name: 'John' };
}

@Injectable({
  providedIn: 'root'
})
export class UserService {
  getUsers() {
    return [];
  }
}

@NgModule({
  declarations: [UserComponent],
  providers: [UserService]
})
export class UserModule {}

