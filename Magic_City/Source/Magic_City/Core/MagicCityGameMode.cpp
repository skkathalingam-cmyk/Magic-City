#include "Core/MagicCityGameMode.h"
#include "Characters/MagicCityCharacterBase.h"
#include "Core/MagicCityPlayerController.h"

AMagicCityGameMode::AMagicCityGameMode()
{
	DefaultPawnClass = AMagicCityCharacterBase::StaticClass();
	PlayerControllerClass = AMagicCityPlayerController::StaticClass();
}
