#include <efi.h>
#include <efilib.h>
EFI_STATUS efi_main(EFI_HANDLE image, EFI_SYSTEM_TABLE *st) {
 InitializeLib(image,st);
 EFI_GUID pci=EFI_PCI_IO_PROTOCOL_GUID, gop=EFI_GRAPHICS_OUTPUT_PROTOCOL_GUID;
 EFI_HANDLE *handles;
 UINTN count,i,s,b,d,f;
 EFI_INPUT_KEY key;
 Print(L"VegaRevive preboot inventory\r\n");
 if (!EFI_ERROR(uefi_call_wrapper(BS->LocateHandleBuffer,5,ByProtocol,&pci,NULL,&count,&handles))) {
  for(i=0;i<count;i++){
   EFI_PCI_IO_PROTOCOL *p;
   UINT32 hdr[3];
   if(EFI_ERROR(uefi_call_wrapper(BS->HandleProtocol,3,handles[i],&pci,(VOID**)&p))) continue;
   if(EFI_ERROR(uefi_call_wrapper(p->Pci.Read,5,p,EfiPciIoWidthUint32,0,3,hdr)) || hdr[2]>>24 != 3) continue;
   if(!EFI_ERROR(uefi_call_wrapper(p->GetLocation,5,p,&s,&b,&d,&f)))
    Print(L"PCI %04x:%02x:%02x.%x  %04x:%04x\r\n",s,b,d,f,(UINTN)(hdr[0]&65535),(UINTN)(hdr[0]>>16));
  }
  FreePool(handles);
 }
 if(!EFI_ERROR(uefi_call_wrapper(BS->LocateHandleBuffer,5,ByProtocol,&gop,NULL,&count,&handles))){
  for(i=0;i<count;i++){
   EFI_DEVICE_PATH *path=DevicePathFromHandle(handles[i]);
   CHAR16 *name=path?DevicePathToStr(path):NULL;
   Print(L"GOP %d %s\r\n",i,name?name:L"(no path)");
   if(name) FreePool(name);
  }
  FreePool(handles);
 } else Print(L"No GOP handles found\r\n");
 Print(L"Photograph this screen. Press any key to exit.\r\n");
 while(uefi_call_wrapper(st->ConIn->ReadKeyStroke,2,st->ConIn,&key)==EFI_NOT_READY)
  WaitForSingleEvent(st->ConIn->WaitForKey,0);
 return EFI_SUCCESS;
}
